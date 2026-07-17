import logging
import uuid
from typing import Any

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt
from langsmith import traceable
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.core.redaction import redact_text, redact_value
from app.core.tracing import trace_inputs, trace_outputs
from app.db.models import Answer, Concept, Question, WorkflowRun
from app.db.repositories.runs import get_run
from app.services.llm_service import LLMService
from app.services.markdown_export_service import MarkdownExportService
from app.services.mode_service import ModeService
from app.services.retrieval_service import RetrievalService
from app.services.web_research_service import WebResearchService
from app.workflows.conditions import should_improve
from app.workflows.nodes import (
    analyze_input,
    evaluate_concept,
    generate_concepts,
    generate_questions,
    improve_concept,
    load_mode,
    needs_external_research,
    rank_concepts,
    refine_concept,
    research_web,
    retrieve_context,
    save_output,
)
from app.workflows.state import CreativeWorkflowState

logger = logging.getLogger(__name__)
_CHECKPOINTER = InMemorySaver()
_SNAPSHOT_STRING_LIMIT = 12_000
_SNAPSHOT_LIST_LIMIT = 20
_SNAPSHOT_CONCEPT_CONTENT_LIMIT = 2_000


class CreativeWorkflowEngine:
    def __init__(
        self,
        session: AsyncSession,
        mode_service: ModeService | None = None,
        llm_service: LLMService | None = None,
        markdown_export_service: MarkdownExportService | None = None,
        web_research_service: WebResearchService | None = None,
    ) -> None:
        self.session = session
        self.mode_service = mode_service or ModeService()
        self.llm_service = llm_service or LLMService()
        self.retrieval_service = RetrievalService(session=session, mode_service=self.mode_service)
        self.markdown_export_service = markdown_export_service or MarkdownExportService()
        self.web_research_service = web_research_service or WebResearchService()

    @traceable(
        run_type="chain",
        name="creative_workflow.start_until_wait",
        tags=["creative_workflow", "start"],
        process_inputs=trace_inputs,
        process_outputs=trace_outputs,
    )
    async def start_until_wait(self, run_id: str) -> CreativeWorkflowState:
        run_model = await get_run(self.session, run_id)
        state = self._initial_state(run_model)
        graph = self._build_full_graph()
        config = self._graph_config(run_id, "start", thread_id=self._thread_id(run_model))

        try:
            result = await graph.ainvoke(state, config=config)
            state = self._strip_interrupt(result)
            await self._store_graph_state(
                run_id,
                state,
                status="waiting_for_user",
                next_node="wait_for_user_selection_and_answers",
            )
            return state
        except Exception as exc:
            await self._mark_failed_if_terminal(run_id, exc)
            if not self._is_recoverable_workflow_error(exc):
                await self._delete_checkpoint_thread(run_id)
            raise

    @traceable(
        run_type="chain",
        name="creative_workflow.resume_to_finish",
        tags=["creative_workflow", "resume"],
        process_inputs=trace_inputs,
        process_outputs=trace_outputs,
    )
    async def resume_to_finish(self, run_id: str) -> CreativeWorkflowState:
        run_model = await get_run(self.session, run_id)
        thread_id = self._thread_id(run_model)
        resume_payload = {
            "selected_concept_id": await self._selected_concept_id(run_id),
            "user_answers": await self._answers_for_run(run_id),
        }

        try:
            graph = self._build_full_graph()
            config = self._graph_config(run_id, "resume", thread_id=thread_id)
            checkpoint = await graph.aget_state(config)
            if not checkpoint.next:
                logger.info(
                    "No active LangGraph checkpoint found for run_id=%s; "
                    "using finish graph fallback.",
                    run_id,
                )
                result = await self._run_finish_graph_from_database(run_id, resume_payload)
                state = self._strip_interrupt(result)
                await self._store_graph_state(run_id, state, status="completed", next_node=None)
                await self._delete_checkpoint_thread(run_id)
                return state

            result = await graph.ainvoke(
                Command(resume=resume_payload),
                config=config,
            )
            if self._is_interrupted(result):
                logger.info(
                    "No active LangGraph checkpoint found for run_id=%s; "
                    "using finish graph fallback.",
                    run_id,
                )
                result = await self._run_finish_graph_from_database(run_id, resume_payload)

            state = self._strip_interrupt(result)
            await self._store_graph_state(run_id, state, status="completed", next_node=None)
            await self._delete_checkpoint_thread(run_id)
            return state
        except Exception as exc:
            await self._mark_failed_if_terminal(run_id, exc)
            if not self._is_recoverable_workflow_error(exc):
                await self._delete_checkpoint_thread(run_id)
            raise

    @traceable(
        run_type="chain",
        name="creative_workflow.finish_graph_fallback",
        tags=["creative_workflow", "fallback"],
        process_inputs=trace_inputs,
        process_outputs=trace_outputs,
    )
    async def _run_finish_graph_from_database(
        self,
        run_id: str,
        resume_payload: dict[str, Any],
    ) -> CreativeWorkflowState:
        run_model = await get_run(self.session, run_id)
        state = self._state_from_run(run_model)
        state["selected_concept_id"] = resume_payload["selected_concept_id"]
        state["user_answers"] = resume_payload["user_answers"]
        graph = self._build_finish_graph()
        result = await graph.ainvoke(
            state,
            config=self._graph_config(
                run_id,
                "resume_fallback",
                thread_id=self._thread_id(run_model),
            ),
        )
        return self._strip_interrupt(result)

    def _build_full_graph(self) -> Any:
        graph = self._new_graph()
        self._add_start_nodes(graph)
        self._add_finish_nodes(graph)

        graph.add_edge(START, "load_mode")
        graph.add_edge("load_mode", "analyze_input")
        graph.add_edge("analyze_input", "retrieve_knowledge")
        graph.add_edge("retrieve_knowledge", "needs_external_research")
        graph.add_conditional_edges(
            "needs_external_research",
            self._route_external_research,
            {"research": "research_web", "skip": "generate_concepts"},
        )
        graph.add_edge("research_web", "generate_concepts")
        graph.add_edge("generate_concepts", "rank_concepts")
        graph.add_edge("rank_concepts", "generate_questions")
        graph.add_edge("generate_questions", "wait_for_user_selection_and_answers")
        graph.add_edge("wait_for_user_selection_and_answers", "refine_selected_concept")
        self._add_finish_edges(graph, entry_node="refine_selected_concept")

        return graph.compile(checkpointer=_CHECKPOINTER, name="creative_workflow")

    def _build_finish_graph(self) -> Any:
        graph = self._new_graph()
        self._add_finish_nodes(graph)
        graph.add_edge(START, "refine_selected_concept")
        self._add_finish_edges(graph, entry_node="refine_selected_concept")
        return graph.compile(name="creative_workflow_finish")

    def _new_graph(self) -> StateGraph:
        return StateGraph(CreativeWorkflowState)

    def _add_start_nodes(self, graph: StateGraph) -> None:
        graph.add_node("load_mode", self._load_mode_node)
        graph.add_node("analyze_input", self._analyze_input_node)
        graph.add_node("retrieve_knowledge", self._retrieve_knowledge_node)
        graph.add_node("needs_external_research", self._needs_external_research_node)
        graph.add_node("research_web", self._research_web_node)
        graph.add_node("generate_concepts", self._generate_concepts_node)
        graph.add_node("rank_concepts", self._rank_concepts_node)
        graph.add_node("generate_questions", self._generate_questions_node)
        graph.add_node(
            "wait_for_user_selection_and_answers",
            self._wait_for_user_selection_and_answers_node,
        )

    def _add_finish_nodes(self, graph: StateGraph) -> None:
        graph.add_node("refine_selected_concept", self._refine_selected_concept_node)
        graph.add_node("evaluate_output", self._evaluate_output_node)
        graph.add_node("improve_output", self._improve_output_node)
        graph.add_node("save_markdown", self._save_markdown_node)

    def _add_finish_edges(self, graph: StateGraph, entry_node: str) -> None:
        graph.add_edge(entry_node, "evaluate_output")
        graph.add_conditional_edges(
            "evaluate_output",
            should_improve,
            {"improve": "improve_output", "save": "save_markdown"},
        )
        graph.add_edge("improve_output", "evaluate_output")
        graph.add_edge("save_markdown", END)

    def _route_external_research(self, state: CreativeWorkflowState) -> str:
        return "research" if state.get("external_research_needed") else "skip"

    @traceable(
        run_type="chain",
        name="node.load_mode",
        tags=["creative_workflow", "node"],
        process_inputs=trace_inputs,
        process_outputs=trace_outputs,
    )
    async def _load_mode_node(self, state: CreativeWorkflowState) -> CreativeWorkflowState:
        return await load_mode.run(state, self.session, self.mode_service, self.llm_service)

    @traceable(
        run_type="chain",
        name="node.analyze_input",
        tags=["creative_workflow", "node"],
        process_inputs=trace_inputs,
        process_outputs=trace_outputs,
    )
    async def _analyze_input_node(self, state: CreativeWorkflowState) -> CreativeWorkflowState:
        return await analyze_input.run(state, self.session, self.mode_service, self.llm_service)

    @traceable(
        run_type="retriever",
        name="node.retrieve_knowledge",
        tags=["creative_workflow", "node"],
        process_inputs=trace_inputs,
        process_outputs=trace_outputs,
    )
    async def _retrieve_knowledge_node(self, state: CreativeWorkflowState) -> CreativeWorkflowState:
        return await retrieve_context.run(state, self.session, self.retrieval_service)

    @traceable(
        run_type="chain",
        name="node.needs_external_research",
        tags=["creative_workflow", "node", "decision"],
        process_inputs=trace_inputs,
        process_outputs=trace_outputs,
    )
    async def _needs_external_research_node(
        self,
        state: CreativeWorkflowState,
    ) -> CreativeWorkflowState:
        return await needs_external_research.run(
            state,
            self.session,
            self.llm_service,
            self.web_research_service,
        )

    @traceable(
        run_type="tool",
        name="node.research_web",
        tags=["creative_workflow", "node", "web_research"],
        process_inputs=trace_inputs,
        process_outputs=trace_outputs,
    )
    async def _research_web_node(self, state: CreativeWorkflowState) -> CreativeWorkflowState:
        return await research_web.run(state, self.session, self.web_research_service)

    @traceable(
        run_type="chain",
        name="node.generate_concepts",
        tags=["creative_workflow", "node"],
        process_inputs=trace_inputs,
        process_outputs=trace_outputs,
    )
    async def _generate_concepts_node(self, state: CreativeWorkflowState) -> CreativeWorkflowState:
        return await generate_concepts.run(state, self.session, self.llm_service)

    @traceable(
        run_type="chain",
        name="node.rank_concepts",
        tags=["creative_workflow", "node"],
        process_inputs=trace_inputs,
        process_outputs=trace_outputs,
    )
    async def _rank_concepts_node(self, state: CreativeWorkflowState) -> CreativeWorkflowState:
        return await rank_concepts.run(state, self.session, self.llm_service)

    @traceable(
        run_type="chain",
        name="node.generate_questions",
        tags=["creative_workflow", "node"],
        process_inputs=trace_inputs,
        process_outputs=trace_outputs,
    )
    async def _generate_questions_node(self, state: CreativeWorkflowState) -> CreativeWorkflowState:
        return await generate_questions.run(state, self.session, self.llm_service)

    @traceable(
        run_type="chain",
        name="node.wait_for_user_selection_and_answers",
        tags=["creative_workflow", "node", "interrupt"],
        process_inputs=trace_inputs,
        process_outputs=trace_outputs,
    )
    async def _wait_for_user_selection_and_answers_node(
        self,
        state: CreativeWorkflowState,
    ) -> dict[str, Any]:
        resume_payload = interrupt(
            {
                "run_id": state["run_id"],
                "status": "waiting_for_user_answers",
                "questions": state.get("questions", []),
                "concepts": state.get("concepts", []),
            }
        )
        if not isinstance(resume_payload, dict):
            return {}
        return {
            "selected_concept_id": resume_payload.get("selected_concept_id"),
            "user_answers": resume_payload.get("user_answers", {}),
        }

    @traceable(
        run_type="chain",
        name="node.refine_selected_concept",
        tags=["creative_workflow", "node"],
        process_inputs=trace_inputs,
        process_outputs=trace_outputs,
    )
    async def _refine_selected_concept_node(
        self,
        state: CreativeWorkflowState,
    ) -> CreativeWorkflowState:
        return await refine_concept.run(state, self.session, self.llm_service)

    @traceable(
        run_type="chain",
        name="node.evaluate_output",
        tags=["creative_workflow", "node"],
        process_inputs=trace_inputs,
        process_outputs=trace_outputs,
    )
    async def _evaluate_output_node(self, state: CreativeWorkflowState) -> CreativeWorkflowState:
        return await evaluate_concept.run(state, self.session, self.llm_service)

    @traceable(
        run_type="chain",
        name="node.improve_output",
        tags=["creative_workflow", "node"],
        process_inputs=trace_inputs,
        process_outputs=trace_outputs,
    )
    async def _improve_output_node(self, state: CreativeWorkflowState) -> CreativeWorkflowState:
        return await improve_concept.run(state, self.session, self.llm_service)

    @traceable(
        run_type="chain",
        name="node.save_markdown",
        tags=["creative_workflow", "node"],
        process_inputs=trace_inputs,
        process_outputs=trace_outputs,
    )
    async def _save_markdown_node(self, state: CreativeWorkflowState) -> CreativeWorkflowState:
        return await save_output.run(state, self.session, self.markdown_export_service)

    def _initial_state(self, run_model: WorkflowRun) -> CreativeWorkflowState:
        return {
            "project_id": str(run_model.project_id),
            "run_id": str(run_model.id),
            "mode_key": run_model.mode_key,
            "user_prompt": run_model.input_prompt,
            "mode_config": {},
            "extracted_intent": {},
            "missing_inputs": [],
            "retrieved_chunks": [],
            "context_summary": "",
            "external_research_needed": False,
            "web_research_query": None,
            "web_research_results": [],
            "web_research_summary": "",
            "concepts": [],
            "concept_rankings": [],
            "selected_concept_id": None,
            "questions": [],
            "user_answers": {},
            "refined_output": None,
            "evaluation": None,
            "improvement_count": 0,
            "max_improvements": 2,
            "final_output": None,
            "exported_markdown_path": None,
            "errors": [],
            "workflow_phase": "start",
        }

    def _state_from_run(self, run_model: WorkflowRun) -> CreativeWorkflowState:
        retrieved_context = run_model.retrieved_context or {}
        extracted = run_model.extracted_intent or {}
        metadata = run_model.metadata_ or {}
        generated_mode_config = metadata.get("generated_mode_config")
        mode_config = (
            generated_mode_config
            if isinstance(generated_mode_config, dict)
            else self.mode_service.get_mode(run_model.mode_key)
        )
        graph_metadata = metadata.get("langgraph")
        graph_state = (
            graph_metadata.get("state_snapshot")
            if isinstance(graph_metadata, dict)
            else None
        )
        if isinstance(graph_state, dict):
            state = self._strip_interrupt(graph_state)
            self._ensure_state_defaults(state)
            state["selected_concept_id"] = metadata.get("selected_concept_id") or state.get(
                "selected_concept_id"
            )
            state["final_output"] = run_model.final_output
            state["exported_markdown_path"] = metadata.get("exported_markdown_path")
            return state

        return {
            "project_id": str(run_model.project_id),
            "run_id": str(run_model.id),
            "mode_key": run_model.mode_key,
            "user_prompt": run_model.input_prompt,
            "mode_config": mode_config,
            "extracted_intent": extracted.get("intent", extracted),
            "missing_inputs": extracted.get("missing_inputs", []),
            "retrieved_chunks": retrieved_context.get("chunks", []),
            "context_summary": retrieved_context.get("summary", ""),
            "external_research_needed": False,
            "web_research_query": None,
            "web_research_results": [],
            "web_research_summary": "",
            "concepts": [],
            "concept_rankings": [],
            "selected_concept_id": metadata.get("selected_concept_id"),
            "questions": [],
            "user_answers": {},
            "refined_output": None,
            "evaluation": None,
            "improvement_count": 0,
            "max_improvements": 2,
            "final_output": run_model.final_output,
            "exported_markdown_path": metadata.get("exported_markdown_path"),
            "errors": [],
            "workflow_phase": "resume",
        }

    def _ensure_state_defaults(self, state: dict[str, Any]) -> None:
        state.setdefault("external_research_needed", False)
        state.setdefault("web_research_query", None)
        state.setdefault("web_research_results", [])
        state.setdefault("web_research_summary", "")
        state.setdefault("concept_rankings", [])
        state.setdefault("workflow_phase", "resume")

    async def _selected_concept_id(self, run_id: str) -> str | None:
        result = await self.session.scalars(
            select(Concept.id)
            .where(Concept.run_id == uuid.UUID(run_id), Concept.selected.is_(True))
            .limit(1)
        )
        selected = result.first()
        return str(selected) if selected else None

    async def _answers_for_run(self, run_id: str) -> dict[str, str]:
        result = await self.session.execute(
            select(Question, Answer)
            .join(Answer, Answer.question_id == Question.id)
            .where(Question.run_id == uuid.UUID(run_id))
            .order_by(Question.created_at)
        )
        return {str(question.id): answer.answer_text for question, answer in result.all()}

    async def _store_graph_state(
        self,
        run_id: str,
        state: CreativeWorkflowState,
        *,
        status: str,
        next_node: str | None,
    ) -> None:
        await self.session.rollback()
        run_model = await self.session.get(WorkflowRun, uuid.UUID(run_id))
        if not run_model:
            return

        metadata = dict(run_model.metadata_ or {})
        metadata["langgraph"] = {
            "runtime": "langgraph",
            "thread_id": self._thread_id(run_model),
            "status": status,
            "next_node": next_node,
            "state_snapshot": self._serializable_state(state),
        }
        run_model.metadata_ = metadata
        await self.session.commit()

    async def _mark_failed_if_terminal(self, run_id: str, exc: Exception) -> None:
        if isinstance(exc, AppError) and exc.code == "INVALID_WORKFLOW_STATE":
            return
        await self.session.rollback()
        run_model = await self.session.get(WorkflowRun, uuid.UUID(run_id))
        if not run_model:
            return
        metadata = dict(run_model.metadata_ or {})
        errors = list(metadata.get("errors", []))
        errors.append(self._error_record(exc))
        metadata["errors"] = errors[-5:]
        metadata["langgraph"] = {
            **dict(metadata.get("langgraph") or {}),
            "runtime": "langgraph",
            "thread_id": self._thread_id(run_model),
            "status": "failed",
        }
        run_model.metadata_ = metadata
        run_model.status = "failed"
        await self.session.commit()

    def _error_record(self, exc: Exception) -> dict[str, Any]:
        record: dict[str, Any] = {
            "type": type(exc).__name__,
            "message": redact_text(str(exc), max_length=1_000),
        }
        if isinstance(exc, AppError):
            record["code"] = exc.code
            record["details"] = self._compact_json_value(exc.details)
        return record

    def _graph_config(
        self,
        run_id: str,
        phase: str,
        *,
        thread_id: str | None = None,
    ) -> dict[str, Any]:
        graph_thread_id = thread_id or run_id
        return {
            "configurable": {"thread_id": graph_thread_id},
            "run_name": f"creative_workflow_{phase}",
            "tags": ["creative_workflow", phase],
            "metadata": {"run_id": run_id, "phase": phase, "thread_id": graph_thread_id},
        }

    def _thread_id(self, run_model: WorkflowRun) -> str:
        metadata = dict(run_model.metadata_ or {})
        prompt_revision = int(metadata.get("prompt_revision") or 0)
        if prompt_revision <= 0:
            return str(run_model.id)
        return f"{run_model.id}:prompt-{prompt_revision}"

    def _strip_interrupt(self, state: dict[str, Any]) -> CreativeWorkflowState:
        return {
            key: value for key, value in state.items() if not key.startswith("__")
        }  # type: ignore[return-value]

    def _is_interrupted(self, state: dict[str, Any]) -> bool:
        return bool(state.get("__interrupt__"))

    def _serializable_state(self, state: CreativeWorkflowState) -> dict[str, Any]:
        snapshot = {
            key: value
            for key, value in self._strip_interrupt(dict(state)).items()
            if key not in {"errors"} or value
        }
        return {
            key: self._compact_snapshot_value(key, value)
            for key, value in snapshot.items()
        }

    def _compact_snapshot_value(self, key: str, value: Any) -> Any:
        if key in {"retrieved_chunks", "web_research_results"}:
            return []
        if key == "concepts" and isinstance(value, list):
            return [self._compact_concept_snapshot(item) for item in value[:_SNAPSHOT_LIST_LIMIT]]
        return self._compact_json_value(value)

    def _compact_concept_snapshot(self, concept: Any) -> Any:
        if not isinstance(concept, dict):
            return self._compact_json_value(concept)

        compact = dict(concept)
        if isinstance(compact.get("content"), str):
            compact["content"] = compact["content"][:_SNAPSHOT_CONCEPT_CONTENT_LIMIT]
        return self._compact_json_value(compact)

    def _compact_json_value(self, value: Any) -> Any:
        return redact_value(
            value,
            max_string_length=_SNAPSHOT_STRING_LIMIT,
            max_list_items=_SNAPSHOT_LIST_LIMIT,
        )

    async def _delete_checkpoint_thread(self, run_id: str) -> None:
        try:
            await _CHECKPOINTER.adelete_thread(run_id)
        except Exception:
            logger.warning(
                "Could not delete LangGraph checkpoint thread run_id=%s",
                run_id,
                exc_info=True,
            )

    def _is_recoverable_workflow_error(self, exc: Exception) -> bool:
        return isinstance(exc, AppError) and exc.code == "INVALID_WORKFLOW_STATE"


def build_langgraph() -> Any:
    """Return the executable graph structure with placeholder nodes for tooling/docs."""
    graph = StateGraph(CreativeWorkflowState)
    for node_name in (
        "load_mode",
        "analyze_input",
        "retrieve_knowledge",
        "needs_external_research",
        "research_web",
        "generate_concepts",
        "rank_concepts",
        "generate_questions",
        "wait_for_user_selection_and_answers",
        "refine_selected_concept",
        "evaluate_output",
        "improve_output",
        "save_markdown",
    ):
        graph.add_node(node_name, lambda state: state)

    graph.add_edge(START, "load_mode")
    graph.add_edge("load_mode", "analyze_input")
    graph.add_edge("analyze_input", "retrieve_knowledge")
    graph.add_edge("retrieve_knowledge", "needs_external_research")
    graph.add_conditional_edges(
        "needs_external_research",
        lambda state: "research" if state.get("external_research_needed") else "skip",
        {"research": "research_web", "skip": "generate_concepts"},
    )
    graph.add_edge("research_web", "generate_concepts")
    graph.add_edge("generate_concepts", "rank_concepts")
    graph.add_edge("rank_concepts", "generate_questions")
    graph.add_edge("generate_questions", "wait_for_user_selection_and_answers")
    graph.add_edge("wait_for_user_selection_and_answers", "refine_selected_concept")
    graph.add_edge("refine_selected_concept", "evaluate_output")
    graph.add_conditional_edges(
        "evaluate_output",
        should_improve,
        {"improve": "improve_output", "save": "save_markdown"},
    )
    graph.add_edge("improve_output", "evaluate_output")
    graph.add_edge("save_markdown", END)
    return graph.compile(name="creative_workflow_shape")
