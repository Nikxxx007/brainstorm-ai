from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.core.config import Settings, get_settings
from app.core.security import safe_slug
from app.db.models import Concept, ConceptVersion, Evaluation, WorkflowRun


class MarkdownExportService:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def export_run_output(
        self,
        run: WorkflowRun,
        concept: Concept,
        version: ConceptVersion,
        evaluation: Evaluation | None,
        mode_config: dict[str, Any],
    ) -> str:
        target_dir = self._target_dir(mode_config)
        target_dir.mkdir(parents=True, exist_ok=True)

        now = datetime.now(timezone.utc)
        slug = safe_slug(concept.title, fallback=str(run.id))
        template = mode_config.get("save", {}).get("filename_template", "{date}-{slug}.md")
        filename = template.format(date=now.date().isoformat(), slug=slug)
        path = target_dir / filename

        context_paths = []
        if run.retrieved_context:
            context_paths = [
                chunk.get("source_path")
                for chunk in run.retrieved_context.get("chunks", [])
                if chunk.get("source_path")
            ]

        score = float(evaluation.total_score) if evaluation and evaluation.total_score is not None else None
        content = self._render_markdown(
            run=run,
            concept=concept,
            version=version,
            evaluation=evaluation,
            mode_config=mode_config,
            context_paths=context_paths,
            created=now,
            score=score,
        )
        path.write_text(content, encoding="utf-8")
        return path.as_posix()

    def _target_dir(self, mode_config: dict[str, Any]) -> Path:
        output_folder = Path(mode_config.get("save", {}).get("output_folder", "Generated"))

        vault_path = self.settings.configured_vault_path
        if vault_path:
            return vault_path / output_folder

        generated_path = self.settings.configured_generated_outputs_path
        if generated_path:
            parts = output_folder.parts
            if parts and parts[0].lower() == "generated":
                return generated_path.joinpath(*parts[1:])
            return generated_path / output_folder

        parts = output_folder.parts
        if parts and parts[0].lower() == "generated":
            output_folder = Path(*parts[1:]) if len(parts) > 1 else Path()
        return Path.cwd() / "generated_outputs" / output_folder

    def _render_markdown(
        self,
        *,
        run: WorkflowRun,
        concept: Concept,
        version: ConceptVersion,
        evaluation: Evaluation | None,
        mode_config: dict[str, Any],
        context_paths: list[str],
        created: datetime,
        score: float | None,
    ) -> str:
        context_lines = "\n".join(f"- {path}" for path in dict.fromkeys(context_paths)) or "- None"
        criteria_lines = ""
        if evaluation:
            criteria_lines = "\n".join(
                f"- {key}: {value.get('score')} - {value.get('reason')}"
                for key, value in evaluation.criteria.items()
            )

        return f"""---
type: generated_output
project_id: "{run.project_id}"
run_id: "{run.id}"
mode: "{run.mode_key}"
status: "final"
score: {score if score is not None else "null"}
created: "{created.date().isoformat()}"
---

# {concept.title}

## Final Output

{version.content}

## Context Used

{context_lines}

## Evaluation

Score: {score if score is not None else "Not evaluated"} / 5

### Criteria

{criteria_lines or "No criteria recorded."}

### Critique

{evaluation.critique if evaluation and evaluation.critique else "No critique recorded."}

### Suggestions

{evaluation.suggestions if evaluation and evaluation.suggestions else "No suggestions recorded."}

## Metadata

- Mode: {mode_config.get("name", run.mode_key)}
- Run ID: {run.id}
- Concept ID: {concept.id}
- Version: {version.version_number}
"""
