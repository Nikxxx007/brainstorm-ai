import argparse
import asyncio

from app.core.database import AsyncSessionLocal
from app.services.obsidian_service import ObsidianService


async def main() -> None:
    parser = argparse.ArgumentParser(description="Index an Obsidian Markdown vault.")
    parser.add_argument("path", help="Path to the Obsidian vault")
    parser.add_argument("--force", action="store_true", help="Re-index unchanged files")
    args = parser.parse_args()

    async with AsyncSessionLocal() as session:
        stats = await ObsidianService().index_vault(session, args.path, force=args.force)
        print(
            f"indexed_files={stats.indexed_files} "
            f"skipped_files={stats.skipped_files} "
            f"chunks_created={stats.chunks_created}"
        )


if __name__ == "__main__":
    asyncio.run(main())
