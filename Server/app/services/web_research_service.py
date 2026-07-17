import asyncio
import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

from app.core.config import Settings, get_settings
from app.core.errors import AppError

_MAX_PROVIDER_RESPONSE_BYTES = 1_000_000
_MAX_RESULT_CONTENT_CHARS = 2_000
_MAX_RESEARCH_SUMMARY_CHARS = 12_000


@dataclass
class WebResearchPackage:
    query: str
    results: list[dict[str, Any]]
    summary: str


class WebResearchService:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def is_available(self, mode_config: dict[str, Any] | None = None) -> bool:
        if not self.settings.web_research_enabled:
            return False

        mode_research = (mode_config or {}).get("research", {})
        if not bool(mode_research.get("web_search_enabled", False)):
            return False

        provider = self.settings.web_search_provider.lower()
        if provider == "tavily":
            return bool(self.settings.tavily_api_key)
        return False

    async def search(
        self,
        query: str,
        mode_config: dict[str, Any],
        limit: int | None = None,
    ) -> WebResearchPackage:
        provider = self.settings.web_search_provider.lower()
        if provider != "tavily":
            raise AppError(
                "WEB_RESEARCH_ERROR",
                "Unsupported web search provider.",
                details={"provider": provider},
            )

        results, answer = await asyncio.to_thread(
            self._search_tavily,
            query,
            mode_config,
            limit or self.settings.web_search_max_results,
        )
        return WebResearchPackage(
            query=query,
            results=results,
            summary=self._summarize(query=query, answer=answer, results=results),
        )

    def _search_tavily(
        self,
        query: str,
        mode_config: dict[str, Any],
        limit: int,
    ) -> tuple[list[dict[str, Any]], str]:
        research_config = mode_config.get("research", {})
        payload: dict[str, Any] = {
            "query": query,
            "max_results": max(1, min(limit, self.settings.web_search_max_results)),
            "search_depth": research_config.get("search_depth", "basic"),
            "include_answer": True,
            "include_raw_content": False,
        }

        if include_domains := research_config.get("include_domains"):
            payload["include_domains"] = include_domains
        if exclude_domains := research_config.get("exclude_domains"):
            payload["exclude_domains"] = exclude_domains

        request = urllib.request.Request(
            self.settings.tavily_search_url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.settings.tavily_api_key or ''}",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(
                request,
                timeout=self.settings.web_search_timeout_seconds,
            ) as response:
                body_bytes = response.read(_MAX_PROVIDER_RESPONSE_BYTES + 1)
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise AppError(
                "WEB_RESEARCH_ERROR",
                "Web search provider returned an error.",
                details={"status": exc.code, "body": detail[:1_000]},
            ) from exc
        except urllib.error.URLError as exc:
            raise AppError(
                "WEB_RESEARCH_ERROR",
                "Could not reach web search provider.",
                details={"reason": str(exc.reason)},
            ) from exc

        if len(body_bytes) > _MAX_PROVIDER_RESPONSE_BYTES:
            raise AppError(
                "WEB_RESEARCH_ERROR",
                "Web search provider response was too large.",
                details={"max_bytes": _MAX_PROVIDER_RESPONSE_BYTES},
            )

        body = body_bytes.decode("utf-8")
        data = json.loads(body)
        results = [
            {
                "title": str(item.get("title") or ""),
                "url": str(item.get("url") or ""),
                "content": str(item.get("content") or "")[:_MAX_RESULT_CONTENT_CHARS],
                "score": item.get("score"),
            }
            for item in data.get("results", [])
        ]
        return results, str(data.get("answer") or "")

    def _summarize(self, query: str, answer: str, results: list[dict[str, Any]]) -> str:
        parts = [f"Web research query: {query}"]
        if answer:
            parts.append(f"Answer summary: {answer}")

        for index, result in enumerate(results, start=1):
            title = result.get("title") or "Untitled"
            url = result.get("url") or ""
            content = (result.get("content") or "").strip()
            parts.append(f"{index}. {title}\nURL: {url}\n{content}")

        return "\n\n".join(parts)[:_MAX_RESEARCH_SUMMARY_CHARS]
