import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Concept, WorkflowRun
from app.db.repositories.concepts import select_concept


class ConceptService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def select_for_run(self, run_id: uuid.UUID, concept_id: uuid.UUID) -> Concept:
        concept = await select_concept(self.session, run_id, concept_id)
        run_model = await self.session.get(WorkflowRun, run_id)
        if run_model:
            metadata = dict(run_model.metadata_ or {})
            metadata["selected_concept_id"] = str(concept.id)
            run_model.metadata_ = metadata
        await self.session.commit()
        return concept
