from pathlib import Path

from app.core.errors import AppError


def resolve_existing_directory(path: str | Path) -> Path:
    resolved = Path(path).expanduser().resolve()
    if not resolved.exists() or not resolved.is_dir():
        raise AppError(
            "INVALID_PATH",
            "The requested path must exist and be a directory.",
            details={"path": str(path)},
        )
    return resolved


def ensure_path_inside(path: Path, base: Path, *, code: str = "INVALID_PATH") -> Path:
    resolved_path = path.expanduser().resolve()
    resolved_base = base.expanduser().resolve()
    if resolved_path != resolved_base and resolved_base not in resolved_path.parents:
        raise AppError(code, "Path is outside the allowed directory.", details={"path": str(path)})
    return resolved_path


def safe_slug(value: str, *, fallback: str = "output") -> str:
    slug = "".join(ch.lower() if ch.isalnum() else "-" for ch in value).strip("-")
    while "--" in slug:
        slug = slug.replace("--", "-")
    return slug[:80] or fallback
