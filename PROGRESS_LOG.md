# BidKit — Weekly Development & Progress Log (SEL-311 CEP)

**Repository:** https://github.com/XPSTARTS/BidKit---A-Proposal-and-Bid-Builder-for-Freelancers  
**Group Members:** Abdul Moid (`09-131242-001`, `@XPSTARTS`) & Zain-ul-Abideen (`09-131242-093`, `@Zain-ul-abideen-hashmi`)  
**Instructor:** Engr. Saad Mazhar Khan (BSE-5 Morning, Fall 2026)

| Week / Date | Work Done | Member(s) | Problems Encountered | Next Step | Commit Ref |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Week 1** (2026-11-25) | Repository setup, README, `.gitignore`, SRS, SDS, and low-fidelity wireframes committed. | Abdul Moid & Zain-ul-Abideen | Aligning scope between commercial proposals and academic rubrics. | Implement core PostgreSQL models and Client CRUD endpoints. | `docs/` initial |
| **Week 2** (2026-11-29 – 2026-12-01) | Built SQLAlchemy 6-table schema, JWT auth, RBAC, Client CRUD, templates, live preview, and admin backend. | Abdul Moid & Zain-ul-Abideen | FastAPI 422 validation status constant mismatch and SQLAlchemy eager loading on `Proposal`. | Integrate AI structured generation and Mermaid diagram synthesis. | `0ea2308`, `7f22daf`, `352c5d7` |
| **Week 3** (2026-12-02 – 2026-12-06) | Built React/TypeScript SPA, Mermaid diagram renderer, GitHub OAuth, multi-studio prompts, and Pytest/Ruff CI suite. | Abdul Moid & Zain-ul-Abideen | SQLite CI test engine failed on Postgres `pool_size` arguments; TypeScript Lucide prop types. | Refine A4 PDF export, SVG scaling, and multi-tier diagram colors. | `bfa0f91`, `b40890d`, `0c1fa5e`, `85165ae` |
| **Week 4** (2026-12-07 – 2026-12-10) | Upgraded WeasyPrint `PdfExporter` (Markdown tables, SVG `<text>` fallback), added optional PDF/DOCX/MD parser, Qoumi Consolas template, and structured CV entries. | Abdul Moid & Zain-ul-Abideen | WeasyPrint dropped Mermaid `<foreignObject>` labels and clipped tall SVGs; duplicate schema class in `schemas/ai.py`. | Finalize Assignment 4 report, high-fidelity conformance PDF, and tag `v1.0`. | `c5fb379`, `fc63e4d`, `5b050bf`, `69cb511` |