from typing import Any, NotRequired, Optional, TypedDict


class RetrievedChunk(TypedDict):
    chunk_id: str
    source_id: str
    source_path: str
    title: Optional[str]
    text: str
    score: float
    metadata: dict[str, Any]


class ConceptDraft(TypedDict):
    id: Optional[str]
    title: str
    angle: str
    summary: str
    content: Optional[str]
    risks: list[str]
    questions: list[str]
    ranking: NotRequired[dict[str, Any]]


class WorkflowQuestion(TypedDict):
    id: Optional[str]
    question_text: str
    reason: str


class EvaluationResult(TypedDict):
    total_score: float
    criteria: dict[str, dict[str, Any]]
    critique: str
    suggestions: str


class WebResearchResult(TypedDict):
    title: str
    url: str
    content: str
    score: float | None


class CreativeWorkflowState(TypedDict):
    project_id: str
    run_id: str
    mode_key: str

    user_prompt: str
    mode_config: dict[str, Any]

    extracted_intent: dict[str, Any]
    missing_inputs: list[str]

    retrieved_chunks: list[RetrievedChunk]
    context_summary: str

    external_research_needed: bool
    web_research_query: Optional[str]
    web_research_results: list[WebResearchResult]
    web_research_summary: str

    concepts: list[ConceptDraft]
    concept_rankings: list[dict[str, Any]]
    selected_concept_id: Optional[str]

    questions: list[WorkflowQuestion]
    user_answers: dict[str, str]

    refined_output: Optional[str]
    evaluation: Optional[EvaluationResult]

    improvement_count: int
    max_improvements: int

    final_output: Optional[str]
    exported_markdown_path: Optional[str]

    errors: list[str]
    workflow_phase: str
