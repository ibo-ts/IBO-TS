"""Knowledge RAG routes — retrieval (ChromaDB) + free-model generation (auto_switcher).

New, isolated endpoint set. Does not modify any existing route, auth, trading,
or vector module. Reuses:
  - core.vector_db.query()         (existing local ChromaDB semantic search)
  - core.ai_switcher.auto_switcher (existing free Gemini/OpenRouter rotation,
                                     with speed/balanced/deep reasoning modes)
so there is no new paid dependency and no second vector store.
"""
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from api.routes.auth_routes import get_current_user
from core.ai_switcher import auto_switcher
from core.vector_db import query as vector_query

router = APIRouter(
    prefix="/api/v1/knowledge",
    tags=["Knowledge RAG"],
    dependencies=[Depends(get_current_user)],
)

_SYSTEM_PROMPT = (
    "You are IBOTS' knowledge assistant. Answer ONLY using the numbered context "
    "passages given to you. If the context does not contain the answer, say so "
    "plainly instead of guessing. After each claim, cite the passage number(s) "
    "it came from in square brackets, e.g. [1] or [1,3]. Reply in the same "
    "language the question was asked in."
)


class AskIn(BaseModel):
    collection: str = Field(..., description="ChromaDB collection to search")
    query_text: str = Field(..., description="The question to answer")
    n_results: int = Field(default=5, ge=1, le=20, description="Passages to retrieve")
    mode: Optional[str] = Field(
        default=None, description="Reasoning mode: speed | balanced | deep"
    )
    where: Optional[Dict[str, Any]] = Field(default=None, description="Metadata filter")


class Source(BaseModel):
    index: int
    doc_id: str
    text: str
    metadata: Dict[str, Any]
    distance: Optional[float] = None


class AskOut(BaseModel):
    answer: str
    sources: List[Source]
    provider: str
    model: str
    is_live_ai: bool


def _build_sources(raw: Dict[str, Any]) -> List[Source]:
    ids = (raw.get("ids") or [[]])[0]
    docs = (raw.get("documents") or [[]])[0]
    metas = (raw.get("metadatas") or [[]])[0]
    dists = (raw.get("distances") or [[]])[0]
    out: List[Source] = []
    for i, doc_id in enumerate(ids):
        out.append(Source(
            index=i + 1,
            doc_id=doc_id,
            text=docs[i] if i < len(docs) else "",
            metadata=(metas[i] if i < len(metas) else {}) or {},
            distance=dists[i] if i < len(dists) else None,
        ))
    return out


@router.post("/ask", response_model=AskOut)
async def ask(payload: AskIn):
    """Retrieve relevant passages, then ask the free LLM rotation to answer from them only."""
    try:
        raw = vector_query(
            collection_name=payload.collection,
            query_text=payload.query_text,
            n_results=payload.n_results,
            where=payload.where,
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Retrieval failed: {exc}",
        )

    sources = _build_sources(raw)
    if not sources:
        return AskOut(
            answer="No relevant passages were found in this collection for that question.",
            sources=[], provider="none", model="none", is_live_ai=False,
        )

    context = "\n\n".join(f"[{s.index}] {s.text}" for s in sources)
    prompt = f"Context passages:\n{context}\n\nQuestion: {payload.query_text}"

    if payload.mode:
        auto_switcher.set_mode(payload.mode)

    result = await auto_switcher.execute_completion(
        prompt=prompt,
        system_prompt=_SYSTEM_PROMPT,
        max_tokens=800,
        timeout=20.0,
    )

    if not result.get("ok"):
        return AskOut(
            answer="The free model rotation is temporarily unavailable; the retrieved "
                   "passages are still returned below so you can read them directly.",
            sources=sources, provider="none", model="none", is_live_ai=False,
        )

    return AskOut(
        answer=result.get("text", ""),
        sources=sources,
        provider=result.get("provider", "unknown"),
        model=result.get("model", "unknown"),
        is_live_ai=True,
    )
