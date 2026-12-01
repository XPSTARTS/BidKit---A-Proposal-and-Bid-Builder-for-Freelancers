import base64
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import requests
from jinja2 import Environment, FileSystemLoader, select_autoescape
from weasyprint import HTML

from app.core.exceptions import ExportError
from app.models.proposal import Proposal, VisualType
from app.models.user import User

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates_html"
jinja_env = Environment(
    loader=FileSystemLoader(str(TEMPLATES_DIR)),
    autoescape=select_autoescape(["html"]),
)


@dataclass(frozen=True)
class ExportedFile:
    content: bytes
    filename: str
    media_type: str


class BaseExporter(ABC):
    """Abstract base class for polymorphic proposal exporters (PDF, future DOCX)."""

    @staticmethod
    def safe_filename(title: str, extension: str) -> str:
        slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", title.strip()).strip("_")
        slug = slug[:60] or "Proposal"
        return f"BidKit_{slug}.{extension}"

    @abstractmethod
    def export(self, proposal: Proposal, owner: User) -> ExportedFile:
        raise NotImplementedError


class PdfExporter(BaseExporter):
    """Renders a proposal's Jinja2 A4 HTML/CSS template into a print-ready PDF via WeasyPrint."""

    @staticmethod
    def _render_mermaid_to_svg(diagram_code: str) -> str | None:
        try:
            encoded = base64.urlsafe_b64encode(diagram_code.encode("utf-8")).decode("ascii")
            resp = requests.get(f"https://mermaid.ink/svg/{encoded}", timeout=4)
            if resp.status_code == 200 and "<svg" in resp.text:
                svg = resp.text
                # Constrain SVG width inside A4 margins
                svg = re.sub(
                    r"<svg\b",
                    '<svg style="max-width:100%; height:auto; max-height:240px;" ',
                    svg,
                    count=1,
                )
                return svg
        except Exception:
            return None
        return None

    def build_html(self, proposal: Proposal, owner: User) -> str:
        template = jinja_env.get_template(proposal.template.layout_file)
        taxable = Decimal(proposal.subtotal) - Decimal(proposal.discount)
        tax_amount = (taxable * (Decimal(proposal.tax_rate) / Decimal("100"))).quantize(Decimal("0.01"))

        mermaid_svg: str | None = None
        if proposal.visual_type == VisualType.MERMAID.value and proposal.diagram_code:
            mermaid_svg = self._render_mermaid_to_svg(proposal.diagram_code)

        return template.render(
            proposal=proposal,
            client=proposal.client,
            owner=owner,
            tax_amount=tax_amount,
            mermaid_svg=mermaid_svg,
            generated_date=datetime.now(timezone.utc).strftime("%B %d, %Y"),
        )

    def export(self, proposal: Proposal, owner: User) -> ExportedFile:
        try:
            html_content = self.build_html(proposal, owner)
            pdf_bytes = HTML(string=html_content).write_pdf()
        except Exception as exc:
            raise ExportError(
                "Failed to render proposal PDF document.",
                details={"proposal_id": proposal.id, "reason": str(exc)},
            ) from exc

        return ExportedFile(
            content=pdf_bytes,
            filename=self.safe_filename(proposal.title, "pdf"),
            media_type="application/pdf",
        )