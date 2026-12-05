from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.proposal import Proposal, ProposalItem


class ProposalRepository:
    def __init__(self, db: Session):
        self.db = db

    def _base_query(self):
        return select(Proposal).options(
            selectinload(Proposal.client),
            selectinload(Proposal.template),
            selectinload(Proposal.items),
        )

    def get_by_id(self, proposal_id: int) -> Proposal | None:
        return self.db.scalar(self._base_query().where(Proposal.id == proposal_id))

    def list_by_user(
        self,
        user_id: int,
        status: str | None = None,
        search: str | None = None,
        doc_type: str | None = None,
        ) -> list[Proposal]:
        stmt = (
            select(Proposal)
            .options(
                selectinload(Proposal.client),
                selectinload(Proposal.template),
                selectinload(Proposal.items),
            )
            .where(Proposal.user_id == user_id)
            .order_by(Proposal.updated_at.desc())
        )
        if doc_type:
            stmt = stmt.where(Proposal.doc_type == doc_type)
        if status:
            stmt = stmt.where(Proposal.status == status)
        if search and search.strip():
            term = f"%{search.strip()}%"
            stmt = stmt.where(Proposal.title.ilike(term))
        return list(self.db.scalars(stmt).all())

    def save(self, proposal: Proposal) -> Proposal:
        self.db.add(proposal)
        self.db.commit()
        return self.get_by_id(proposal.id)  # type: ignore[return-value]

    def replace_items(self, proposal: Proposal, new_items: list[ProposalItem]) -> None:
        proposal.items.clear()
        self.db.flush()
        proposal.items.extend(new_items)

    def delete(self, proposal: Proposal) -> None:
        self.db.delete(proposal)
        self.db.commit()