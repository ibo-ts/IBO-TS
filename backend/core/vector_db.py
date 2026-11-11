"""Vector database layer using ChromaDB (local, serverless, file-based).

Used for semantic search over trading signals, chart patterns, and AI context.
No external server required — data persisted under data/vector_db.
"""
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import chromadb

VECTOR_DB_DIR = Path(os.getenv("VECTOR_DB_PATH", "./data/vector_db"))
VECTOR_DB_DIR.mkdir(parents=True, exist_ok=True)

_client = None


def get_client():
    """Return a singleton ChromaDB PersistentClient."""
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(path=str(VECTOR_DB_DIR))
    return _client


def _clean_meta(metadata: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Return a non-empty metadata dict (ChromaDB rejects {})."""
    return metadata if metadata else {"_": ""}


def get_or_create_collection(name: str, metadata: Optional[Dict[str, Any]] = None):
    """Get or create a ChromaDB collection by name."""
    client = get_client()
    return client.get_or_create_collection(name=name, metadata=_clean_meta(metadata))


def add_document(
    collection_name: str,
    doc_id: str,
    text: str,
    metadata: Optional[Dict[str, Any]] = None,
) -> str:
    """Add a text document (with embedding) to a collection."""
    collection = get_or_create_collection(collection_name)
    collection.add(documents=[text], ids=[doc_id], metadatas=[_clean_meta(metadata)])
    return doc_id


def add_documents(
    collection_name: str,
    doc_ids: List[str],
    texts: List[str],
    metadatas: Optional[List[Dict[str, Any]]] = None,
) -> List[str]:
    """Batch add documents to a collection."""
    collection = get_or_create_collection(collection_name)
    clean_metas = [_clean_meta(m) for m in (metadatas or [{} for _ in doc_ids])]
    collection.add(documents=texts, ids=doc_ids, metadatas=clean_metas)
    return doc_ids


def query(
    collection_name: str,
    query_text: str,
    n_results: int = 5,
    where: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Semantic search: return most similar documents to query_text."""
    collection = get_or_create_collection(collection_name)
    kwargs: Dict[str, Any] = {"query_texts": [query_text], "n_results": n_results}
    if where:
        kwargs["where"] = where
    return collection.query(**kwargs)


def delete_document(collection_name: str, doc_id: str) -> None:
    """Delete a document by id."""
    collection = get_or_create_collection(collection_name)
    collection.delete(ids=[doc_id])


def list_collections() -> List[str]:
    """List all collection names."""
    client = get_client()
    return [c.name for c in client.list_collections()]
