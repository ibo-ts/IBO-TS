"""Keeps the 'project_knowledge' ChromaDB collection in sync with the live
project on every startup: every Markdown doc in the repo, plus the FastAPI
app's actual route list (method, path, name, docstring).

Re-indexed on each boot (so after every deploy — i.e. after any merged
change), meaning /api/v1/knowledge/ask with collection="project_knowledge"
is automatically current with the latest code and docs. No manual re-ingest
step is needed. Safe to call repeatedly; the collection is rebuilt from
scratch each run so renamed/removed files and routes don't linger.
"""
import logging
from pathlib import Path
from typing import Any, List

from core.vector_db import add_documents, get_client

logger = logging.getLogger("ProjectKnowledgeIndexer")

COLLECTION = "project_knowledge"
REPO_ROOT = Path(__file__).resolve().parents[2]
_CHUNK_SIZE = 1500
_SKIP_SUBSTRINGS = ("node_modules", "/.git/", "static/dist", "static/assets", "/.venv/")


def _chunks(text: str, size: int = _CHUNK_SIZE) -> List[str]:
    text = text.strip()
    if not text:
        return []
    return [text[i:i + size] for i in range(0, len(text), size)]


def _index_markdown_docs() -> int:
    ids, texts, metas = [], [], []
    for md in REPO_ROOT.rglob("*.md"):
        rel = str(md.relative_to(REPO_ROOT))
        if any(s in rel for s in _SKIP_SUBSTRINGS):
            continue
        try:
            content = md.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for i, chunk in enumerate(_chunks(content)):
            ids.append(f"md::{rel}::{i}")
            texts.append(chunk)
            metas.append({"source": rel, "kind": "doc", "chunk": i})
    if ids:
        add_documents(COLLECTION, ids, texts, metas)
    return len(ids)


def _index_live_routes(app: Any) -> int:
    ids, texts, metas = [], [], []
    for route in getattr(app, "routes", []):
        path = getattr(route, "path", None)
        methods = getattr(route, "methods", None)
        if not path or not methods:
            continue
        endpoint = getattr(route, "endpoint", None)
        doc = ((getattr(endpoint, "__doc__", None) or "").strip())
        name = getattr(route, "name", "") or ""
        method_str = ",".join(sorted(methods))
        text = f"{method_str} {path} ({name}). {doc}".strip()
        ids.append(f"route::{path}::{method_str}")
        texts.append(text)
        metas.append({"source": path, "kind": "route", "methods": method_str})
    if ids:
        add_documents(COLLECTION, ids, texts, metas)
    return len(ids)


def reindex_project_knowledge(app: Any = None) -> dict:
    """Rebuild the project_knowledge collection from current docs + live routes.

    Safe no-op on any error (never raises) so a startup indexing failure can
    never take down the API, trading, or auth.
    """
    try:
        client = get_client()
        try:
            client.delete_collection(COLLECTION)
        except Exception:
            pass  # didn't exist yet on first run
        docs_count = _index_markdown_docs()
        routes_count = _index_live_routes(app) if app is not None else 0
        logger.info(
            "[project_knowledge] re-indexed: %d doc chunks, %d routes",
            docs_count, routes_count,
        )
        return {"docs": docs_count, "routes": routes_count}
    except Exception as exc:  # noqa: BLE001
        logger.warning("[project_knowledge] indexing skipped: %s", exc)
        return {"docs": 0, "routes": 0, "error": str(exc)}
