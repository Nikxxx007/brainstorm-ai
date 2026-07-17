import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from sqlalchemy import delete, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import KnowledgeChunk, KnowledgeSource
from app.db.repositories.knowledge import get_source_by_path
from app.services.embedding_service import EmbeddingService


@dataclass
class ParsedMarkdown:
    path: Path
    relative_path: str
    title: str
    tags: list[str]
    frontmatter: dict[str, Any]
    body: str
    content_hash: str


@dataclass
class MarkdownChunk:
    text: str
    chunk_index: int
    heading_path: str | None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class IndexStats:
    indexed_files: int = 0
    skipped_files: int = 0
    chunks_created: int = 0


class ObsidianService:
    def __init__(self, embedding_service: EmbeddingService | None = None) -> None:
        self.embedding_service = embedding_service or EmbeddingService()

    def scan_markdown_files(self, vault_path: str | Path) -> list[Path]:
        root = Path(vault_path).expanduser().resolve()
        files: list[Path] = []
        for path in root.rglob("*.md"):
            relative_parts = path.relative_to(root).parts
            if ".obsidian" in relative_parts or any(part.startswith(".") for part in relative_parts):
                continue
            files.append(path)
        return sorted(files)

    def parse_markdown_file(self, path: Path, vault_path: str | Path | None = None) -> ParsedMarkdown:
        root = Path(vault_path).expanduser().resolve() if vault_path else path.parent
        raw = path.read_text(encoding="utf-8")
        frontmatter, body = self._extract_frontmatter(raw)
        title = self._extract_title(path, frontmatter, body)
        tags = self._extract_tags(frontmatter, body)
        content_hash = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        relative_path = path.resolve().relative_to(root).as_posix()
        return ParsedMarkdown(
            path=path,
            relative_path=relative_path,
            title=title,
            tags=tags,
            frontmatter=frontmatter,
            body=body,
            content_hash=content_hash,
        )

    def chunk_markdown(self, parsed: ParsedMarkdown) -> list[MarkdownChunk]:
        sections = self._split_sections(parsed.body)
        chunks: list[MarkdownChunk] = []
        for heading_path, section_text in sections:
            for text in self._split_long_text(section_text):
                clean = text.strip()
                if len(clean) < 40:
                    continue
                chunks.append(
                    MarkdownChunk(
                        text=clean,
                        chunk_index=len(chunks),
                        heading_path=heading_path,
                        metadata={
                            "file_path": parsed.relative_path,
                            "title": parsed.title,
                            "tags": parsed.tags,
                            "heading_path": heading_path,
                            "source_type": "obsidian_markdown",
                        },
                    )
                )
        return chunks

    async def index_vault(self, session: AsyncSession, vault_path: str | Path, force: bool = False) -> IndexStats:
        root = Path(vault_path).expanduser().resolve()
        stats = IndexStats()

        for file_path in self.scan_markdown_files(root):
            parsed = self.parse_markdown_file(file_path, root)
            source = await get_source_by_path(session, parsed.relative_path)
            if source and source.content_hash == parsed.content_hash and not force:
                stats.skipped_files += 1
                continue

            chunks = self.chunk_markdown(parsed)
            embeddings = await self.embedding_service.embed_documents([chunk.text for chunk in chunks])

            if source:
                source.title = parsed.title
                source.tags = parsed.tags
                source.content_hash = parsed.content_hash
                source.metadata_ = {"frontmatter": parsed.frontmatter}
                source.last_indexed_at = func.now()
                source.updated_at = func.now()
                await session.execute(delete(KnowledgeChunk).where(KnowledgeChunk.source_id == source.id))
            else:
                source = KnowledgeSource(
                    source_type="obsidian_markdown",
                    path=parsed.relative_path,
                    title=parsed.title,
                    tags=parsed.tags,
                    content_hash=parsed.content_hash,
                    metadata_={"frontmatter": parsed.frontmatter},
                )
                session.add(source)
                await session.flush()

            for chunk, embedding in zip(chunks, embeddings, strict=False):
                session.add(
                    KnowledgeChunk(
                        source_id=source.id,
                        chunk_text=chunk.text,
                        chunk_index=chunk.chunk_index,
                        heading_path=chunk.heading_path,
                        metadata_=chunk.metadata,
                        embedding=embedding,
                    )
                )

            stats.indexed_files += 1
            stats.chunks_created += len(chunks)

        await session.commit()
        return stats

    def _extract_frontmatter(self, raw: str) -> tuple[dict[str, Any], str]:
        if not raw.startswith("---"):
            return {}, raw

        parts = raw.split("---", 2)
        if len(parts) < 3:
            return {}, raw

        try:
            frontmatter = yaml.safe_load(parts[1]) or {}
        except yaml.YAMLError:
            frontmatter = {}
        if not isinstance(frontmatter, dict):
            frontmatter = {}
        return frontmatter, parts[2].lstrip()

    def _extract_title(self, path: Path, frontmatter: dict[str, Any], body: str) -> str:
        title = frontmatter.get("title")
        if isinstance(title, str) and title.strip():
            return title.strip()

        for line in body.splitlines():
            if line.startswith("# "):
                return line[2:].strip()
        return path.stem

    def _extract_tags(self, frontmatter: dict[str, Any], body: str) -> list[str]:
        tags: set[str] = set()
        frontmatter_tags = frontmatter.get("tags") or frontmatter.get("tag")
        if isinstance(frontmatter_tags, str):
            tags.update(tag.strip().lstrip("#") for tag in re.split(r"[, ]+", frontmatter_tags) if tag.strip())
        elif isinstance(frontmatter_tags, list):
            tags.update(str(tag).strip().lstrip("#") for tag in frontmatter_tags if str(tag).strip())

        tags.update(match.group(1) for match in re.finditer(r"(?<!\w)#([\w/-]+)", body))
        return sorted(tags)

    def _split_sections(self, body: str) -> list[tuple[str | None, str]]:
        sections: list[tuple[str | None, str]] = []
        heading_stack: list[str] = []
        buffer: list[str] = []
        current_heading: str | None = None

        def flush() -> None:
            nonlocal buffer
            text = "\n".join(buffer).strip()
            if text:
                sections.append((current_heading, text))
            buffer = []

        for line in body.splitlines():
            match = re.match(r"^(#{1,6})\s+(.+)$", line)
            if match:
                flush()
                level = len(match.group(1))
                title = match.group(2).strip()
                heading_stack[:] = heading_stack[: level - 1]
                heading_stack.append(title)
                current_heading = " > ".join(heading_stack)
            buffer.append(line)

        flush()
        return sections or [(None, body)]

    def _split_long_text(self, text: str, chunk_words: int = 1000, overlap_words: int = 150) -> list[str]:
        words = text.split()
        if len(words) <= chunk_words:
            return [text]

        chunks: list[str] = []
        start = 0
        while start < len(words):
            end = min(start + chunk_words, len(words))
            chunks.append(" ".join(words[start:end]))
            if end >= len(words):
                break
            start = max(0, end - overlap_words)
        return chunks
