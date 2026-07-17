import uuid
from datetime import datetime
from typing import Any

from pydantic import Field

from app.schemas.common import APIModel
from app.schemas.concept import ConceptRead
from app.schemas.evaluation import EvaluationRead


class RunCreate(APIModel):
    project_id: uuid.UUID
    mode_key: str = Field(min_length=1)
    input_prompt: str = Field(min_length=1)
    mode_proposal_id: uuid.UUID | None = None


class RunPromptUpdate(APIModel):
    input_prompt: str = Field(min_length=1)


class RunCreated(APIModel):
    run_id: uuid.UUID
    status: str
    mode_proposal_id: uuid.UUID | None = None


class RunSummary(APIModel):
    id: uuid.UUID
    project_id: uuid.UUID
    mode_proposal_id: uuid.UUID | None = None
    mode_key: str
    input_prompt: str
    status: str
    final_output: str | None
    created_at: datetime
    updated_at: datetime


class QuestionRead(APIModel):
    id: uuid.UUID
    run_id: uuid.UUID
    concept_id: uuid.UUID | None
    question_text: str
    reason: str | None
    status: str
    created_at: datetime


class AnswerRead(APIModel):
    id: uuid.UUID
    question_id: uuid.UUID
    answer_text: str
    created_at: datetime


class SubmitAnswer(APIModel):
    question_id: uuid.UUID
    answer_text: str = Field(min_length=1)


class SubmitAnswersRequest(APIModel):
    answers: list[SubmitAnswer]


class RunStartResponse(APIModel):
    run_id: uuid.UUID
    status: str
    concepts: list[ConceptRead]
    questions: list[QuestionRead]
    retrieved_context: dict[str, Any] | None


class RunFinalizeResponse(APIModel):
    run_id: uuid.UUID
    status: str
    final_output: str | None
    evaluation: EvaluationRead | None
    exported_markdown_path: str | None


class RunRead(APIModel):
    id: uuid.UUID
    project_id: uuid.UUID
    mode_proposal_id: uuid.UUID | None = None
    mode_key: str
    input_prompt: str
    status: str
    extracted_intent: dict[str, Any] | None
    retrieved_context: dict[str, Any] | None
    final_output: str | None
    metadata: dict[str, Any] | None = Field(
        default=None,
        validation_alias="metadata_",
        serialization_alias="metadata",
    )
    created_at: datetime
    updated_at: datetime
    concepts: list[ConceptRead] = []
    questions: list[QuestionRead] = []
    answers: list[AnswerRead] = []
    evaluations: list[EvaluationRead] = []
