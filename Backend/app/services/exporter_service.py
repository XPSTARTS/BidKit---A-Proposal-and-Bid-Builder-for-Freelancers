import html
import re
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from weasyprint import HTML

from app.core.exceptions import ExportError
from app.models.proposal import DocumentType, Proposal
from app.models.user import User

APP_DIR = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = APP_DIR / "templates"
PROPOSAL_TEMPLATES_DIR = APP_DIR / "templates_html"

DOC_TYPE_TEMPLATE_MAP: dict[str, str] = {
    DocumentType.ASSIGNMENT.value: "assignment_academic.html",
    DocumentType.CV_RESUME.value: "cv_resume_executive.html",
    DocumentType.REPORT.value: "report_technical.html",
}


@dataclass
class ExportedFile:
    filename: str
    content: bytes
    media_type: str = "application/pdf"


def _rich_text_filter(value: str | None) -> str:
    """Converts markdown-style bullets and **bold** spans into clean print-safe HTML."""
    if not value:
        return ""
    escaped = html.escape(value)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)

    lines = escaped.splitlines()
    out: list[str] = []
    in_list = False

    for raw_line in lines:
        line = raw_line.strip()
        if line.startswith(("- ", "* ", "• ")):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{line[2:].strip()}</li>")
        else:
            if in_list:
                out.append("</ul>")
                in_list = False
            if line:
                out.append(f"<p>{line}</p>")

    if in_list:
        out.append("</ul>")

    return "\n".join(out)


class PdfExporter:
    def __init__(self) -> None:
        search_paths = [
            str(p) for p in (TEMPLATES_DIR, PROPOSAL_TEMPLATES_DIR) if p.exists()
        ]
        self.env = Environment(
            loader=FileSystemLoader(search_paths),
            autoescape=select_autoescape(["html", "xml"]),
        )
        self.env.filters["rich_text"] = _rich_text_filter

    @staticmethod
    def _sanitize_svg(raw_svg: str | None) -> str | None:
        """Strips active scripts/event handlers while preserving Mermaid vector SVG markup."""
        if not raw_svg or "<svg" not in raw_svg.lower():
            return None
        cleaned = re.sub(
            r"<script\b[^>]*>.*?</script>", "", raw_svg, flags=re.IGNORECASE | re.DOTALL
        )
        cleaned = re.sub(
            r"\son\w+\s*=\s*(['\"]).*?\1", "", cleaned, flags=re.IGNORECASE | re.DOTALL
        )
        cleaned = re.sub(r"javascript:", "", cleaned, flags=re.IGNORECASE)
        return cleaned.strip()

    @staticmethod
    def _slugify(title: str) -> str:
        slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", title.strip()).strip("_")
        return (slug[:60] or "bidkit_document").lower()

    def _resolve_template_name(self, proposal: Proposal, doc_type: str) -> str:
        if doc_type in DOC_TYPE_TEMPLATE_MAP:
            return DOC_TYPE_TEMPLATE_MAP[doc_type]

        candidate = proposal.template.layout_file if proposal.template else ""
        if candidate and (
            (PROPOSAL_TEMPLATES_DIR / candidate).exists()
            or (TEMPLATES_DIR / candidate).exists()
        ):
            return candidate

        for directory in (PROPOSAL_TEMPLATES_DIR, TEMPLATES_DIR):
            if directory.exists():
                html_files = sorted(
                    f.name for f in directory.glob("*.html") if not f.name.startswith("_")
                )
                if html_files:
                    return html_files[0]

        raise ExportError("No A4 HTML template files found on the server.")

    def build_html(
        self,
        proposal: Proposal,
        user: User,
        rendered_svg: str | None = None,
    ) -> str:
        safe_svg = self._sanitize_svg(rendered_svg)
        doc_type = proposal.doc_type or DocumentType.PROPOSAL.value
        accent = proposal.accent_color or "#0F172A"
        created_date = (
            proposal.created_at.strftime("%B %d, %Y") if proposal.created_at else "Draft"
        )

        subtotal = Decimal(proposal.subtotal or 0)
        discount = Decimal(proposal.discount or 0)
        tax_rate = Decimal(proposal.tax_rate or 0)
        taxable = max(Decimal("0.00"), subtotal - discount)
        tax_amount = (taxable * (tax_rate / Decimal("100"))).quantize(Decimal("0.01"))
        total = Decimal(proposal.total or 0)

        template_name = self._resolve_template_name(proposal, doc_type)
        template = self.env.get_template(template_name)

        html_out = template.render(
            proposal=proposal,
            user=user,
            owner=user,
            client=proposal.client,
            items=proposal.items,
            meta=proposal.metadata_json or {},
            doc_type=doc_type,
            accent=accent,
            accent_color=accent,
            created_date=created_date,
            today=created_date,
            subtotal=subtotal,
            discount=discount,
            tax_rate=tax_rate,
            tax_amount=tax_amount,
            total=total,
            rendered_svg=safe_svg,
        )

        # Upgrade <pre> diagram blocks in v1 proposal templates when a vector SVG is supplied
        if safe_svg and doc_type == DocumentType.PROPOSAL.value and "<svg" not in html_out:
            html_out = re.sub(
                r"<pre[^>]*>.*?</pre>",
                f'<div class="svg-wrapper" style="max-width:100%;overflow:hidden;">{safe_svg}</div>',
                html_out,
                count=1,
                flags=re.IGNORECASE | re.DOTALL,
            )

        return html_out

    def export(
        self,
        proposal: Proposal,
        user: User,
        rendered_svg: str | None = None,
    ) -> ExportedFile:
        try:
            html_string = self.build_html(proposal, user, rendered_svg=rendered_svg)
            base_dir = (
                PROPOSAL_TEMPLATES_DIR
                if (proposal.doc_type or DocumentType.PROPOSAL.value) == DocumentType.PROPOSAL.value
                and PROPOSAL_TEMPLATES_DIR.exists()
                else TEMPLATES_DIR
            )
            pdf_bytes = HTML(string=html_string, base_url=str(base_dir)).write_pdf()
        except ExportError:
            raise
        except Exception as exc:
            raise ExportError(
                "WeasyPrint encountered an error while rendering the A4 PDF.",
                details={"reason": str(exc)},
            ) from exc

        prefix = (proposal.doc_type or "proposal").lower()
        filename = f"{prefix}_{self._slugify(proposal.title)}.pdf"
        return ExportedFile(filename=filename, content=pdf_bytes)