import html
import re
from dataclasses import dataclass
from datetime import datetime, timezone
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


def _format_inline_markdown(text: str) -> str:
    """Formats inline **bold**, *italic*, and `code` on already-escaped HTML text."""
    text = re.sub(
        r"`([^`]+?)`",
        r'<code style="background:#f1f5f9;border:1px solid #e2e8f0;padding:1px 4px;border-radius:3px;font-family:\'DejaVu Sans Mono\',monospace;font-size:8.5pt;color:#0f172a;">\1</code>',
        text,
    )
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<em>\1</em>", text)
    return text


def _render_markdown_table(table_lines: list[str]) -> str:
    """Converts a pipe-delimited Markdown table into a clean styled HTML table."""
    rows: list[list[str]] = []
    for raw in table_lines:
        stripped = raw.strip().strip("|")
        cells = [c.strip() for c in stripped.split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c.replace(" ", "")) for c in cells if c):
            continue
        rows.append(cells)

    if not rows:
        return ""

    header = rows[0]
    body = rows[1:]
    parts = [
        '<table style="width:100%;border-collapse:collapse;margin:10px 0 14px 0;font-size:9pt;">',
        "<thead><tr>",
    ]
    for col in header:
        parts.append(
            '<th style="background:#0f172a;color:#ffffff;text-align:left;padding:6px 9px;'
            'border:1px solid #cbd5e1;font-weight:600;">'
            f"{_format_inline_markdown(col)}</th>"
        )
    parts.append("</tr></thead><tbody>")

    for idx, row in enumerate(body):
        bg = "#f8fafc" if idx % 2 == 1 else "#ffffff"
        parts.append(f'<tr style="background:{bg};">')
        for cell in row:
            parts.append(
                '<td style="padding:6px 9px;border:1px solid #cbd5e1;color:#1e293b;vertical-align:top;">'
                f"{_format_inline_markdown(cell)}</td>"
            )
        parts.append("</tr>")

    parts.append("</tbody></table>")
    return "".join(parts)


def _rich_text_filter(value: str | None) -> str:
    """Converts Markdown headings, tables, lists, code blocks, and emphasis into print-safe HTML."""
    if not value:
        return ""

    escaped = html.escape(value)
    lines = escaped.splitlines()
    out: list[str] = []
    list_mode: str | None = None  # "ul" or "ol"
    in_code_block = False
    code_lines: list[str] = []
    table_buffer: list[str] = []

    def close_list() -> None:
        nonlocal list_mode
        if list_mode:
            out.append(f"</{list_mode}>")
            list_mode = None

    def flush_table() -> None:
        nonlocal table_buffer
        if table_buffer:
            out.append(_render_markdown_table(table_buffer))
            table_buffer = []

    for raw_line in lines:
        line = raw_line.strip()

        # Fenced code blocks (``` ... ```)
        if line.startswith("```"):
            close_list()
            flush_table()
            if not in_code_block:
                in_code_block = True
                code_lines = []
            else:
                in_code_block = False
                code_text = "\n".join(code_lines)
                out.append(
                    '<pre style="background:#f8fafc;border:1px solid #cbd5e1;border-radius:4px;'
                    'padding:8px 10px;font-family:\'DejaVu Sans Mono\',monospace;font-size:8.2pt;'
                    'line-height:1.4;white-space:pre-wrap;margin:8px 0 12px 0;color:#0f172a;">'
                    f"{code_text}</pre>"
                )
            continue

        if in_code_block:
            code_lines.append(raw_line)
            continue

        # Markdown pipe tables
        if line.startswith("|") and line.endswith("|") and line.count("|") >= 2:
            close_list()
            table_buffer.append(line)
            continue
        elif table_buffer:
            flush_table()

        if not line:
            close_list()
            continue

        # Subheadings (### and ##)
        if line.startswith("### "):
            close_list()
            heading = _format_inline_markdown(line[4:].strip())
            out.append(
                f'<h4 style="font-size:10.2pt;font-weight:700;color:#0f172a;margin:11px 0 4px 0;'
                f'page-break-after:avoid;">{heading}</h4>'
            )
            continue

        if line.startswith("## "):
            close_list()
            heading = _format_inline_markdown(line[3:].strip())
            out.append(
                f'<h3 style="font-size:11pt;font-weight:700;color:#1e293b;margin:13px 0 5px 0;'
                f'page-break-after:avoid;">{heading}</h3>'
            )
            continue

        # Unordered bullet list
        if line.startswith(("- ", "* ", "• ")):
            if list_mode != "ul":
                close_list()
                out.append('<ul style="margin:4px 0 10px 18px;padding:0;">')
                list_mode = "ul"
            out.append(
                f'<li style="margin-bottom:4px;">{_format_inline_markdown(line[2:].strip())}</li>'
            )
            continue

        # Ordered numbered list
        ol_match = re.match(r"^(\d+)[.)]\s+(.+)$", line)
        if ol_match:
            if list_mode != "ol":
                close_list()
                out.append('<ol style="margin:4px 0 10px 20px;padding:0;">')
                list_mode = "ol"
            out.append(
                f'<li style="margin-bottom:4px;">{_format_inline_markdown(ol_match.group(2).strip())}</li>'
            )
            continue

        close_list()
        out.append(f'<p style="margin:0 0 8px 0;">{_format_inline_markdown(line)}</p>')

    close_list()
    flush_table()
    if in_code_block and code_lines:
        out.append(
            '<pre style="background:#f8fafc;border:1px solid #cbd5e1;border-radius:4px;'
            'padding:8px 10px;font-family:\'DejaVu Sans Mono\',monospace;font-size:8.2pt;'
            'white-space:pre-wrap;margin:8px 0 12px 0;">'
            f"{chr(10).join(code_lines)}</pre>"
        )

    return "\n".join(out)


def _cv_rich_text_filter(value: str | None) -> str:
    """Formats CV entries (**Role** | Org | Dates), bullet lists, and skills tables for WeasyPrint."""
    if not value:
        return ""

    escaped = html.escape(value)
    lines = escaped.splitlines()
    out: list[str] = []
    in_list = False
    table_buffer: list[str] = []

    def close_list() -> None:
        nonlocal in_list
        if in_list:
            out.append("</ul>")
            in_list = False

    def flush_table() -> None:
        nonlocal table_buffer
        if table_buffer:
            out.append(_render_markdown_table(table_buffer))
            table_buffer = []

    for raw_line in lines:
        line = raw_line.strip()

        if line.startswith("|") and line.endswith("|") and line.count("|") >= 2:
            close_list()
            table_buffer.append(line)
            continue
        elif table_buffer:
            flush_table()

        if not line:
            close_list()
            continue

        # Structured CV Entry Header: **Role/Degree** | Organization | Date Range
        if line.startswith("**") and "|" in line:
            close_list()
            parts = [p.strip() for p in line.split("|")]
            primary = _format_inline_markdown(parts[0])
            secondary = _format_inline_markdown(parts[1]) if len(parts) > 1 and parts[1] else ""
            date_str = _format_inline_markdown(parts[2]) if len(parts) > 2 and parts[2] else ""
            secondary_html = (
                f' <span style="color:#475569;font-size:9pt;">&mdash; {secondary}</span>'
                if secondary
                else ""
            )
            out.append(
                '<table style="width:100%;border-collapse:collapse;margin:7px 0 2px 0;page-break-after:avoid;">'
                "<tr>"
                '<td style="padding:0;text-align:left;vertical-align:baseline;font-size:9.5pt;color:#0f172a;">'
                f"{primary}{secondary_html}"
                "</td>"
                '<td style="padding:0;text-align:right;vertical-align:baseline;white-space:nowrap;'
                'font-size:8.5pt;font-weight:600;color:#475569;">'
                f"{date_str}"
                "</td>"
                "</tr></table>"
            )
            continue

        if line.startswith(("- ", "* ", "• ")):
            if not in_list:
                out.append('<ul style="margin:2px 0 7px 16px;padding:0;">')
                in_list = True
            out.append(
                f'<li style="margin-bottom:2.5px;line-height:1.42;color:#1e293b;">'
                f"{_format_inline_markdown(line[2:].strip())}</li>"
            )
            continue

        close_list()
        out.append(f'<p style="margin:0 0 5px 0;line-height:1.45;">{_format_inline_markdown(line)}</p>')

    close_list()
    flush_table()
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
        self.env.filters["cv_rich_text"] = _cv_rich_text_filter

    @staticmethod
    def _sanitize_svg(raw_svg: str | None) -> str | None:
        """Sanitizes Mermaid SVG, preserves crisp viewBox scaling, and ensures WeasyPrint text visibility."""
        if not raw_svg or "<svg" not in raw_svg.lower():
            return None

        cleaned = re.sub(
            r"<script\b[^>]*>.*?</script>", "", raw_svg, flags=re.IGNORECASE | re.DOTALL
        )
        cleaned = re.sub(
            r"\son\w+\s*=\s*(['\"]).*?\1", "", cleaned, flags=re.IGNORECASE | re.DOTALL
        )
        cleaned = re.sub(r"javascript:", "", cleaned, flags=re.IGNORECASE)

        # Convert any <foreignObject> HTML labels into native SVG <text> so WeasyPrint never drops text
        def _foreign_to_svg_text(match: re.Match[str]) -> str:
            attrs = match.group(1)
            inner = match.group(2)
            w_m = re.search(r'\bwidth="([\d.]+)"', attrs)
            h_m = re.search(r'\bheight="([\d.]+)"', attrs)
            cx = float(w_m.group(1)) / 2 if w_m else 0.0
            cy = float(h_m.group(1)) / 2 if h_m else 12.0
            plain = re.sub(r"<br\s*/?>", " ", inner, flags=re.IGNORECASE)
            plain = re.sub(r"<[^>]+>", "", plain).strip()
            if not plain:
                return ""
            return (
                f'<text x="{cx:.1f}" y="{cy:.1f}" text-anchor="middle" '
                f'dominant-baseline="middle" fill="#0f172a" font-size="12" '
                f'font-family="DejaVu Sans, Arial, sans-serif">{html.escape(plain)}</text>'
            )

        cleaned = re.sub(
            r"<foreignObject\b([^>]*)>([\s\S]*?)</foreignObject>",
            _foreign_to_svg_text,
            cleaned,
            flags=re.IGNORECASE,
        )

        # Compute exact proportional pixel bounds from viewBox so tall diagrams never clip off A4
        max_w, max_h = 590.0, 460.0
        target_w, target_h = 560.0, 380.0
        vb_match = re.search(
            r'viewBox\s*=\s*"[\d.-]+\s+[\d.-]+\s+([\d.]+)\s+([\d.]+)"',
            cleaned,
            flags=re.IGNORECASE,
        )
        if vb_match:
            vb_w = max(1.0, float(vb_match.group(1)))
            vb_h = max(1.0, float(vb_match.group(2)))
            scale = min(max_w / vb_w, max_h / vb_h, 1.0)
            target_w = round(vb_w * scale, 1)
            target_h = round(vb_h * scale, 1)

        def _rewrite_root_svg(match: re.Match[str]) -> str:
            attrs = match.group(1)
            attrs = re.sub(
                r'\s(?:width|height|style)\s*=\s*"[^"]*"', "", attrs, flags=re.IGNORECASE
            )
            return (
                f'<svg{attrs} width="{target_w}px" height="{target_h}px" '
                f'style="display:block;margin:0 auto;max-width:100%;height:auto;">'
            )

        cleaned = re.sub(
            r"<svg\b([^>]*)>", _rewrite_root_svg, cleaned, count=1, flags=re.IGNORECASE
        )

        # Override CSS variables with explicit print-safe hex colors so WeasyPrint never uses magenta
        print_style = (
            "<style>"
            "text, tspan, .nodeLabel, .edgeLabel, .cluster-label { "
            "fill: #0f172a !important; color: #0f172a !important; "
            "font-family: 'DejaVu Sans', Arial, sans-serif !important; }"
            ".node rect, .node polygon, .node circle, .node path { stroke: #334155 !important; stroke-width: 1.4px !important; }"
            ".cluster rect { fill: #f8fafc !important; stroke: #94a3b8 !important; stroke-width: 1.2px !important; }"
            ".edgePath .path, .flowchart-link { stroke: #475569 !important; stroke-width: 1.4px !important; }"
            ".marker { fill: #475569 !important; stroke: #475569 !important; }"
            ".edgeLabel rect { fill: #ffffff !important; opacity: 0.92 !important; }"
            "</style>"
        )
        cleaned = re.sub(
            r"(<svg\b[^>]*>)", rf"\1{print_style}", cleaned, count=1, flags=re.IGNORECASE
        )
        return cleaned.strip()

    @staticmethod
    def _slugify(title: str) -> str:
        slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", title.strip()).strip("_")
        return (slug[:60] or "bidkit_document").lower()

    def _resolve_template_name(self, proposal: Proposal, doc_type: str) -> str:
        meta = proposal.metadata_json or {}
        if doc_type == DocumentType.ASSIGNMENT.value:
            tpl_name = (proposal.template.name if proposal.template else "").lower()
            tpl_layout = (proposal.template.layout_file if proposal.template else "").lower()
            if (
                meta.get("assignment_template") == "qoumi"
                or "qoumi" in tpl_name
                or "qoumi" in tpl_layout
            ):
                return "assignment_qoumi.html"
            return "assignment_academic.html"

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
        dt = proposal.created_at or datetime.now(timezone.utc)
        created_date = dt.strftime("%B %d, %Y")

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
            generated_date=created_date,
            today=created_date,
            subtotal=subtotal,
            discount=discount,
            tax_rate=tax_rate,
            tax_amount=tax_amount,
            total=total,
            rendered_svg=safe_svg,
        )

        # Never leak internal pipeline status (draft / lost / sent) into client-facing proposal PDFs
        if doc_type == DocumentType.PROPOSAL.value:
            html_out = re.sub(
                r"<div[^>]*>\s*<strong>\s*Status:\s*</strong>.*?</div>",
                "",
                html_out,
                flags=re.IGNORECASE | re.DOTALL,
            )

        # Upgrade <pre> diagram blocks in v1 proposal templates when a vector SVG is supplied
        if safe_svg and doc_type == DocumentType.PROPOSAL.value and "<svg" not in html_out:
            html_out = re.sub(
                r"<pre[^>]*>.*?</pre>",
                f'<div class="svg-wrapper" style="max-width:100%;overflow:hidden;text-align:center;">{safe_svg}</div>',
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