"""Import a library of papers from a JSON file, optionally archiving their PDFs.

Usage: ``bayes-broker-import-papers papers.json [--archive]``. The file is an object
with a ``papers`` list (see ``schemas.LibraryImport``). Papers are matched by title
and year, so re-importing a file revises them rather than duplicating them.
``--archive`` copies each paper's PDF from its preferred official source into the
object store, skipping papers that already have a copy.
"""

import argparse
import asyncio
from pathlib import Path

from pydantic import ValidationError

from bayes_broker.db.manager import create_database
from bayes_broker.errors import AppError
from bayes_broker.fetchers.manager import create_fetcher
from bayes_broker.settings import Settings
from bayes_broker.storage.manager import create_store

from .errors import PaperFetchError
from .schemas import LibraryImport
from .service import PaperService


async def _import(library: LibraryImport, archive: bool) -> None:
    settings = Settings()
    database = create_database(settings.database_backend)
    try:
        service = PaperService(
            database.unit_of_work,
            create_store(settings.storage_backend),
            create_fetcher(settings.fetcher_backend),
        )
        for imported in await service.import_papers([p.to_paper() for p in library.papers]):
            action = "added  " if imported.created else "revised"
            print(f"{action}  {imported.paper.year}  {imported.paper.title}")
        if not archive:
            return
        for paper in await service.all():
            if paper.archive_key is not None:
                print(f"kept     {paper.title}")
                continue
            try:
                archived = await service.archive(paper.id)
            except PaperFetchError as error:
                print(f"failed   {paper.title}: {error}")
                continue
            status = "archived" if archived else "link only"
            print(f"{status:<8} {paper.title}")
    finally:
        await database.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description="Import papers into the Bayes Broker library.")
    parser.add_argument("file", type=Path, help="JSON file with a 'papers' list")
    parser.add_argument(
        "--archive", action="store_true", help="copy each paper's official PDF into the store"
    )
    args = parser.parse_args()
    try:
        library = LibraryImport.model_validate_json(args.file.read_bytes())
    except (OSError, ValidationError) as error:
        parser.exit(1, f"{error}\n")
    try:
        asyncio.run(_import(library, args.archive))
    except AppError as error:
        parser.exit(1, f"{error}\n")
