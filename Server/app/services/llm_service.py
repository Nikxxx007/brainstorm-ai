import hashlib
import json
import logging
import re
from typing import Any, TypeVar

from fastapi import status
from langsmith import traceable
from pydantic import BaseModel, ValidationError

from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.core.redaction import redact_text, redact_value
from app.core.tracing import trace_inputs, trace_outputs

logger = logging.getLogger(__name__)
OutputModel = TypeVar("OutputModel", bound=BaseModel)


class LLMService:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    @traceable(
        run_type="llm",
        name="llm.generate_structured",
        tags=["llm", "structured_output"],
        process_inputs=trace_inputs,
        process_outputs=trace_outputs,
    )
    async def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        output_schema: type[OutputModel],
        model: str | None = None,
    ) -> OutputModel:
        provider = self.settings.default_llm_provider.lower()
        model_name = model or self.settings.default_text_model

        if not self._has_provider_credentials(provider):
            if self.settings.enable_dev_llm_fallback and self.settings.is_development:
                payload = self._development_payload(output_schema, user_prompt)
                return output_schema.model_validate(payload)
            raise AppError(
                "LLM_PROVIDER_ERROR",
                "No API key is configured for the selected LLM provider.",
                details={"provider": provider},
            )

        schema_instruction = (
            "Return valid JSON only. The JSON must match this schema:\n"
            f"{json.dumps(output_schema.model_json_schema(), ensure_ascii=False)}"
        )
        full_user_prompt = f"{user_prompt}\n\n{schema_instruction}"

        raw = await self._call_provider(provider, system_prompt, full_user_prompt, model_name)
        try:
            return self._parse_output(raw, output_schema)
        except (json.JSONDecodeError, ValidationError) as first_error:
            logger.warning("Structured LLM parsing failed once: %s", first_error)

        repair_prompt = (
            f"{full_user_prompt}\n\nPrevious response was invalid JSON or did not match the schema. "
            "Return corrected JSON only."
        )
        raw = await self._call_provider(provider, system_prompt, repair_prompt, model_name)
        try:
            return self._parse_output(raw, output_schema)
        except (json.JSONDecodeError, ValidationError) as exc:
            logger.error(
                "Structured LLM parsing failed after retry. Raw response: %s",
                redact_text(raw, max_length=2_000),
            )
            raise AppError(
                "LLM_PROVIDER_ERROR",
                "LLM returned invalid structured output.",
                status_code=status.HTTP_502_BAD_GATEWAY,
                details={
                    "provider": provider,
                    "model": model_name,
                    "error_type": type(exc).__name__,
                    "raw_response": self._truncate_provider_payload(raw),
                },
            ) from exc

    def _has_provider_credentials(self, provider: str) -> bool:
        if provider == "openai":
            return bool(self.settings.openai_api_key)
        if provider == "anthropic":
            return bool(self.settings.anthropic_api_key)
        if provider == "glm":
            return bool(self.settings.glm_api_key)
        if provider == "openrouter":
            return bool(self.settings.openrouter_api_key)
        raise AppError("LLM_PROVIDER_ERROR", "Unsupported LLM provider.", details={"provider": provider})

    @traceable(
        run_type="llm",
        name="llm.call_provider",
        tags=["llm", "provider"],
        process_inputs=trace_inputs,
        process_outputs=trace_outputs,
    )
    async def _call_provider(
        self,
        provider: str,
        system_prompt: str,
        user_prompt: str,
        model: str,
    ) -> str:
        if provider == "openai":
            return await self._call_openai(system_prompt, user_prompt, model)
        if provider == "anthropic":
            return await self._call_anthropic(system_prompt, user_prompt, model)
        if provider == "glm":
            return await self._call_glm(system_prompt, user_prompt, model)
        if provider == "openrouter":
            return await self._call_openrouter(system_prompt, user_prompt, model)
        raise AppError("LLM_PROVIDER_ERROR", "Unsupported LLM provider.", details={"provider": provider})

    async def _call_openai(self, system_prompt: str, user_prompt: str, model: str) -> str:
        return await self._call_openai_compatible(
            api_key=self.settings.openai_api_key,
            base_url=None,
            provider="openai",
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            model=model,
        )

    async def _call_glm(self, system_prompt: str, user_prompt: str, model: str) -> str:
        return await self._call_openai_compatible(
            api_key=self.settings.glm_api_key,
            base_url=self.settings.glm_base_url,
            provider="glm",
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            model=model,
        )

    async def _call_openrouter(self, system_prompt: str, user_prompt: str, model: str) -> str:
        headers = {}
        if self.settings.openrouter_site_url:
            headers["HTTP-Referer"] = self.settings.openrouter_site_url
        if self.settings.openrouter_app_name:
            headers["X-Title"] = self.settings.openrouter_app_name

        return await self._call_openai_compatible(
            api_key=self.settings.openrouter_api_key,
            base_url=self.settings.openrouter_base_url,
            provider="openrouter",
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            model=model,
            default_headers=headers or None,
        )

    async def _call_openai_compatible(
        self,
        *,
        api_key: str | None,
        base_url: str | None,
        provider: str,
        system_prompt: str,
        user_prompt: str,
        model: str,
        default_headers: dict[str, str] | None = None,
    ) -> str:
        from openai import AsyncOpenAI, BadRequestError, OpenAIError

        client_kwargs: dict[str, Any] = {"api_key": api_key or ""}
        if base_url:
            client_kwargs["base_url"] = base_url.rstrip("/")
        if default_headers:
            client_kwargs["default_headers"] = default_headers

        client = AsyncOpenAI(**client_kwargs)
        request_payload = {
            "model": model,
            "temperature": 0.3,
            "max_tokens": self._max_output_tokens(),
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        try:
            response = await client.chat.completions.create(**request_payload)
        except BadRequestError as exc:
            if "response_format" not in str(exc):
                raise self._llm_provider_exception(
                    exc,
                    model=model,
                    provider=provider,
                    base_url=base_url,
                ) from exc
            request_payload.pop("response_format")
            try:
                response = await client.chat.completions.create(**request_payload)
            except OpenAIError as retry_exc:
                raise self._llm_provider_exception(
                    retry_exc,
                    model=model,
                    provider=provider,
                    base_url=base_url,
                ) from retry_exc
        except OpenAIError as exc:
            raise self._llm_provider_exception(
                exc,
                model=model,
                provider=provider,
                base_url=base_url,
            ) from exc
        return self._chat_completion_content(response, model=model, provider=provider)

    def _llm_provider_exception(
        self,
        exc: Exception,
        *,
        model: str,
        provider: str,
        base_url: str | None,
    ) -> AppError:
        return AppError(
            "LLM_PROVIDER_ERROR",
            "LLM provider request failed.",
            status_code=status.HTTP_502_BAD_GATEWAY,
            details={
                "provider": provider,
                "model": model,
                "base_url": base_url,
                "error_type": type(exc).__name__,
                "message": redact_text(str(exc), max_length=1_000),
            },
        )

    def _chat_completion_content(
        self,
        response: Any,
        *,
        model: str,
        provider: str | None = None,
    ) -> str:
        choices = getattr(response, "choices", None)
        if not choices:
            raise AppError(
                "LLM_PROVIDER_ERROR",
                "LLM provider returned no completion choices.",
                status_code=status.HTTP_502_BAD_GATEWAY,
                details={
                    "provider": provider,
                    "model": model,
                    "provider_response": self._provider_response_details(response),
                },
            )

        choice = choices[0]
        message = getattr(choice, "message", None)
        content = getattr(message, "content", None) if message is not None else None
        if content is None:
            raise AppError(
                "LLM_PROVIDER_ERROR",
                "LLM provider returned an empty completion message.",
                status_code=status.HTTP_502_BAD_GATEWAY,
                details={
                    "provider": provider,
                    "model": model,
                    "finish_reason": getattr(choice, "finish_reason", None),
                    "provider_response": self._provider_response_details(response),
                },
            )

        if isinstance(content, list):
            text_parts = [
                str(part.get("text") or "")
                if isinstance(part, dict)
                else str(getattr(part, "text", "") or "")
                for part in content
            ]
            content = "\n".join(part for part in text_parts if part)

        return str(content)

    def _provider_response_details(self, response: Any) -> dict[str, Any]:
        if hasattr(response, "model_dump"):
            payload = response.model_dump(mode="json", exclude_none=True)
        elif isinstance(response, dict):
            payload = response
        else:
            payload = {"type": type(response).__name__, "repr": repr(response)}

        return self._truncate_provider_payload(payload)

    def _truncate_provider_payload(self, value: Any, max_length: int = 1_000) -> Any:
        return redact_value(value, max_string_length=max_length, max_list_items=5)

    async def _call_anthropic(self, system_prompt: str, user_prompt: str, model: str) -> str:
        from anthropic import AsyncAnthropic

        client = AsyncAnthropic(api_key=self.settings.anthropic_api_key)
        response = await client.messages.create(
            model=model,
            max_tokens=self._max_output_tokens(),
            temperature=0.3,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        parts = [block.text for block in response.content if getattr(block, "type", None) == "text"]
        return "\n".join(parts) or "{}"

    def _max_output_tokens(self) -> int:
        raw_value = getattr(self.settings, "default_max_output_tokens", 4096)
        try:
            value = int(raw_value)
        except (TypeError, ValueError):
            value = 4096
        return max(256, min(value, 8192))

    def _parse_output(self, raw: str, output_schema: type[OutputModel]) -> OutputModel:
        text = self._extract_json_text(raw)
        payload = json.loads(text)
        return output_schema.model_validate(payload)

    def _extract_json_text(self, raw: str) -> str:
        text = raw.strip()
        text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()

        if text.startswith("```"):
            text = text.strip("`").strip()
            if text.startswith("json"):
                text = text[4:].strip()
            return text

        try:
            json.JSONDecoder().raw_decode(text)
            return text
        except json.JSONDecodeError:
            pass

        object_start = text.find("{")
        array_start = text.find("[")
        starts = [index for index in (object_start, array_start) if index >= 0]
        if not starts:
            return text

        start = min(starts)
        _, end = json.JSONDecoder().raw_decode(text[start:])
        return text[start : start + end]

    def _development_payload(self, output_schema: type[OutputModel], prompt: str) -> dict[str, Any]:
        name = output_schema.__name__
        prompt_excerpt = self._prompt_excerpt(prompt)

        if name == "AnalyzeInputOutput":
            return {
                "extracted_intent": {
                    "summary": prompt_excerpt,
                    "source": "development_fallback",
                },
                "missing_inputs": [],
            }

        if name == "GeneratedModeOutput":
            base = self._topic_from_prompt(prompt)
            return {
                "name": f"{base} Workflow",
                "description": f"Run-specific workflow generated for: {base}.",
                "required_inputs": ["goal", "audience", "constraints"],
                "retrieval": {
                    "folders": [],
                    "tags": [safe for safe in self._slug_words(base)[:5]],
                    "max_chunks": 8,
                },
                "research": {
                    "web_search_enabled": False,
                    "max_results": 5,
                    "search_depth": "basic",
                },
                "generation": {
                    "concepts_count": 3,
                    "output_format": ["title", "angle", "summary", "risks", "questions"],
                },
                "clarification": {
                    "max_questions": 3,
                    "question_focus": ["goal", "audience", "constraints"],
                },
                "refinement": {
                    "style_rules": [
                        "Match the format implied by the user's prompt.",
                        (
                            "Use concrete details from user answers and "
                            "retrieved context."
                        ),
                        "Keep assumptions explicit.",
                    ],
                },
                "quality_criteria": [
                    {
                        "key": "intent_fit",
                        "description": "The output directly satisfies the user's request.",
                    },
                    {
                        "key": "specificity",
                        "description": "The output includes concrete and useful details.",
                    },
                    {
                        "key": "clarity",
                        "description": "The output is easy to understand and well structured.",
                    },
                    {
                        "key": "usefulness",
                        "description": "The output helps the user take the next step.",
                    },
                ],
                "save": {
                    "output_folder": "Generated/Auto",
                    "filename_template": "{date}-{slug}.md",
                },
            }

        if name == "ConceptsOutput":
            base = self._topic_from_prompt(prompt)
            return {
                "concepts": [
                    {
                        "title": f"{base}: practical angle",
                        "angle": "Concrete, experience-led framing",
                        "summary": f"Turn the rough idea into a specific narrative around {base.lower()}.",
                        "content": None,
                        "risks": ["May need a sharper real-world example."],
                        "questions": ["What concrete situation should anchor this idea?"],
                    },
                    {
                        "title": f"{base}: contrarian angle",
                        "angle": "Opinionated take with tension",
                        "summary": f"Position {base.lower()} against a common but weaker default approach.",
                        "content": None,
                        "risks": ["Could sound too broad without evidence."],
                        "questions": ["What belief should this push against?"],
                    },
                    {
                        "title": f"{base}: teaching angle",
                        "angle": "Useful framework or checklist",
                        "summary": f"Make {base.lower()} actionable through a short decision framework.",
                        "content": None,
                        "risks": ["Could become too instructional if the story is missing."],
                        "questions": ["What are the 2-3 steps or criteria you actually use?"],
                    },
                ]
            }

        if name == "ExternalResearchDecisionOutput":
            return {
                "needed": False,
                "query": None,
                "reason": "Development fallback does not call external web research.",
            }

        if name == "RankedConceptsOutput":
            concepts = self._concepts_from_prompt(prompt)
            return {
                "ranked_concepts": [
                    {
                        "concept_id": concept.get("id"),
                        "title": concept.get("title") or f"Concept {index}",
                        "rank": index,
                        "score": max(3.0, 5.0 - ((index - 1) * 0.5)),
                        "reason": "Development fallback ranking based on original concept order.",
                    }
                    for index, concept in enumerate(concepts, start=1)
                ]
            }

        if name == "QuestionsOutput":
            return {
                "questions": [
                    {
                        "question_text": "What concrete example should this output be grounded in?",
                        "reason": "Specific context makes the result more credible and less generic.",
                    },
                    {
                        "question_text": "Who exactly should this be written for?",
                        "reason": "A narrow audience improves tone, detail, and prioritization.",
                    },
                    {
                        "question_text": "What should the reader think or do after reading it?",
                        "reason": "The desired outcome should shape the ending and structure.",
                    },
                ]
            }

        if name in {"RefinedOutput", "ImprovedOutput"}:
            title = self._first_json_field(prompt, "title") or self._topic_from_prompt(prompt)
            answers = self._extract_section(prompt, "User answers:", "Retrieved context:")
            return {
                "content": (
                    f"{title}\n\n"
                    "The strongest version of this idea starts before the visible failure.\n\n"
                    "When teams wait until production is slow, they only see the query. "
                    "The deeper issue is often the product and data model decisions that made the query hard "
                    "to optimize later.\n\n"
                    f"User-provided context: {answers or 'No additional answers were provided.'}\n\n"
                    "Practical takeaway: design around expected access patterns early, then use indexes and "
                    "query tuning as reinforcement instead of rescue work."
                )
            }

        if name == "EvaluationOutput":
            criteria = self._criteria_from_prompt(prompt)
            return {
                "total_score": 4.0,
                "criteria": {
                    key: {"score": 4, "reason": "Meets the baseline for the configured rubric."}
                    for key in criteria
                },
                "critique": "Development fallback evaluation. Configure an LLM provider for real critique.",
                "suggestions": "Add concrete details and sharpen the closing.",
            }

        seed = hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:8]
        return {"value": f"development_fallback_{seed}"}

    def _prompt_excerpt(self, prompt: str) -> str:
        compact = " ".join(prompt.split())
        return compact[:700] or "No prompt supplied."

    def _topic_from_prompt(self, prompt: str) -> str:
        for marker in ("User prompt:", "Prompt:", "user_prompt"):
            if marker in prompt:
                prompt = prompt.split(marker, 1)[1]
                break
        words = [word.strip(".,:;!?") for word in prompt.split() if len(word.strip(".,:;!?")) > 3]
        topic = " ".join(words[:6]) or "Creative concept"
        return topic[:80].capitalize()

    def _slug_words(self, value: str) -> list[str]:
        return [
            word.lower()
            for word in re.findall(r"[A-Za-z0-9]+", value)
            if len(word) > 2
        ]

    def _criteria_from_prompt(self, prompt: str) -> list[str]:
        keys: list[str] = re.findall(r'"key"\s*:\s*"([^"]+)"', prompt)
        for line in prompt.splitlines():
            stripped = line.strip()
            if stripped.startswith("- key:"):
                keys.append(stripped.split(":", 1)[1].strip())
        return list(dict.fromkeys(keys)) or ["clarity", "specificity", "usefulness"]

    def _first_json_field(self, prompt: str, field_name: str) -> str | None:
        match = re.search(rf'"{re.escape(field_name)}"\s*:\s*"([^"]+)"', prompt)
        return match.group(1) if match else None

    def _extract_section(self, prompt: str, start_marker: str, end_marker: str) -> str:
        if start_marker not in prompt:
            return ""
        section = prompt.split(start_marker, 1)[1]
        if end_marker in section:
            section = section.split(end_marker, 1)[0]
        return " ".join(section.split())[:700]

    def _concepts_from_prompt(self, prompt: str) -> list[dict[str, Any]]:
        marker = "Concepts:"
        if marker not in prompt:
            return []
        section = prompt.split(marker, 1)[1]
        try:
            payload = json.JSONDecoder().raw_decode(section.strip())[0]
        except json.JSONDecodeError:
            return []
        return payload if isinstance(payload, list) else []
