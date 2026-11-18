"""Vector database API routes — semantic search over signals & AI context."""
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from api.routes.auth_routes import get_current_user
from core.vault.database import get_db
from core.vault.models import VectorDocument
from core.vector_db import (
    add_document,
    add_documents,
    delete_document,
    list_collections,
    query,
    get_or_create_collection,
)

router = APIRouter(
    prefix="/api/v1/vector",
    tags=["Vector Database"],
    dependencies=[Depends(get_current_user)],
)


class DocumentIn(BaseModel):
    collection: str = Field(..., description="Vector collection name")
    doc_id: str = Field(..., description="Unique document id")
    text: str = Field(..., description="Text content to embed & store")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="JSON metadata")


class DocumentOut(BaseModel):
    doc_id: str
    collection: str
    status: str = "stored"


class QueryIn(BaseModel):
    collection: str = Field(..., description="Vector collection name")
    query_text: str = Field(..., description="Semantic search query text")
    n_results: int = Field(default=5, ge=1, le=50, description="Number of results")
    where: Optional[Dict[str, Any]] = Field(default=None, description="Metadata filter")


@router.post("/documents", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def store_document(payload: DocumentIn):
    """Store a text document in ChromaDB (embedding computed automatically)."""
    try:
        doc_id = add_document(
            collection_name=payload.collection,
            doc_id=payload.doc_id,
            text=payload.text,
            metadata=payload.metadata,
        )
        return DocumentOut(doc_id=doc_id, collection=payload.collection)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to store document: {exc}",
        )


@router.post("/query")
async def semantic_query(payload: QueryIn):
    """Semantic search: returns most similar documents to query_text."""
    try:
        results = query(
            collection_name=payload.collection,
            query_text=payload.query_text,
            n_results=payload.n_results,
            where=payload.where,
        )
        return results
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Vector query failed: {exc}",
        )


@router.get("/collections")
async def collections():
    """List all ChromaDB collections."""
    return {"collections": list_collections()}


@router.delete("/documents/{collection}/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_document(collection: str, doc_id: str):
    """Delete a document from a ChromaDB collection."""
    try:
        delete_document(collection_name=collection, doc_id=doc_id)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete document: {exc}",
        )
    return None
