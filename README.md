# BidKit — A Proposal and Bid Management System for Freelancers

**Course:** Software Construction (SEL-311) — Fall 2026  
**Class:** BSE-5 (Morning)  
**Instructor:** Engr. Saad Mazhar Khan  
**Institution:** Department of Software Engineering, Bahria University, H-11 Campus Islamabad  

---

## 1. Project Description
**BidKit (v1.0)** is a full-stack web application that streamlines how freelancers create, price, customize, export, and track client project proposals. Freelancers can manage client records, build structured proposals with line items, calculate totals automatically through a backend pricing engine, preview changes in real time across five customizable templates, export formatted PDF documents, and track proposal lifecycle statuses (`Draft`, `Exported`, `Sent`, `Won`, `Lost`) with automatic 5-day follow-up alerts.

---

## 2. Planned Technology Stack
| Layer / Concern | Technologies |
| :--- | :--- |
| **Backend** | Python 3.11+, FastAPI, Pydantic, SQLAlchemy ORM, Alembic |
| **Frontend** | React, TypeScript, Vite, Tailwind CSS |
| **Database** | PostgreSQL (Production), SQLite (Local Development & Testing) |
| **Security** | JWT Authentication (`HS256`), `bcrypt` Password Hashing, Role-Based Access Control (`Freelancer`, `Administrator`) |
| **PDF Generation** | HTML/CSS Templates + WeasyPrint (`python-docx` optional) |
| **Testing & Deployment** | `pytest`, Docker, GitHub Actions, Railway (Backend), Vercel (Frontend) |

---

## 3. Group Members & Division of Work
| Role | Name | Enrollment No. | Primary Responsibilities |
| :--- | :--- | :--- | :--- |
| **Member 1** | Abdul Moid | `09-131242-001` | Backend layered architecture, PostgreSQL/SQLAlchemy schema, JWT auth/RBAC, Client & Proposal APIs, Automated Pricing Engine, `pytest` suite |
| **Member 2** | Zain-ul-Abideen | `09-131242-091` | React + TypeScript frontend architecture, Tailwind CSS UI, Split-screen Proposal Builder, Live Preview, 5 Proposal Templates, Dashboard & API integration |

---

## 4. Database Setup (Planned for Construction Phase)
1. **Local Development (SQLite):** Configure `DATABASE_URL=sqlite:///./bidkit.db` in `backend/.env` for zero-config local setup and `pytest` runs.
2. **Production (PostgreSQL):** Create a `bidkit_db` instance and set `DATABASE_URL=postgresql://<user>:<password>@localhost:5432/bidkit_db` along with `JWT_SECRET_KEY`.
3. **Migrations:** Apply schema migrations via `alembic upgrade head`.

---

## 5. How to Run (Planned for Construction Phase)
* **Backend:** `cd backend && pip install -r requirements.txt && uvicorn app.main:app --reload`
* **Frontend:** `cd frontend && npm install && npm run dev`

---

## 6. Assignment 3 Documentation (`docs/`)
* [Project Proposal](docs/BidKit_Project_Proposal.pdf)
* [Software Requirements Specification (SRS)](docs/BidKit_SRS.pdf)
* [Software Design Specification (SDS)](docs/BidKit_SDS.pdf)
* [Low-Fidelity Prototype](docs/BidKit_LowFi_Prototype.pdf)

---

## 7. Screenshots
*(Application screenshots will be added during Assignment 4 implementation.)*