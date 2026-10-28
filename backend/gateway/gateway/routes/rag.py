from fastapi import APIRouter, Query, Depends
from pydantic import BaseModel
from typing import Optional, List

from gateway.model_router import ModelRouter
from gateway.rag.retrieve import search_recipes, search_knowledge, search_all
from gateway.auth.dependencies import get_current_user

router = APIRouter(tags=["rag"])


class SearchResult(BaseModel):
    """Single search result."""
    meta: dict
    distance: float
    kind: Optional[str] = None


class SearchResponse(BaseModel):
    """Search response with query and results."""
    query: str
    results: List[SearchResult]
    count: int


@router.get("/rag/search/recipes", response_model=SearchResponse)
async def search_recipes_endpoint(
    q: str = Query(..., description="Search query for recipes"),
    k: int = Query(5, ge=1, le=20, description="Number of results"),
    user_id: int = Depends(get_current_user)
):
    """Search for recipes using semantic similarity. Requires authentication."""
    router_instance = ModelRouter()
    query_vec = (await router_instance.embed([q]))[0]
    results = search_recipes(query_vec, k=k)

    return SearchResponse(
        query=q,
        results=[SearchResult(**r) for r in results],
        count=len(results)
    )


@router.get("/rag/search/knowledge", response_model=SearchResponse)
async def search_knowledge_endpoint(
    q: str = Query(..., description="Search query for parenting knowledge"),
    k: int = Query(5, ge=1, le=20, description="Number of results"),
    kind: Optional[str] = Query(None, description="Filter by content type: safety, discipline, routines, development, tips"),
    user_id: int = Depends(get_current_user)
):
    """Search for parenting knowledge using semantic similarity. Requires authentication."""
    router_instance = ModelRouter()
    query_vec = (await router_instance.embed([q]))[0]
    results = search_knowledge(query_vec, k=k, kind=kind)

    return SearchResponse(
        query=q,
        results=[SearchResult(**r) for r in results],
        count=len(results)
    )


@router.get("/rag/search/all", response_model=SearchResponse)
async def search_all_endpoint(
    q: str = Query(..., description="Search query across all content"),
    k: int = Query(10, ge=1, le=50, description="Number of results"),
    user_id: int = Depends(get_current_user)
):
    """Search across all content (recipes + knowledge) using semantic similarity. Requires authentication."""
    router_instance = ModelRouter()
    query_vec = (await router_instance.embed([q]))[0]
    results = search_all(query_vec, k=k)

    return SearchResponse(
        query=q,
        results=[SearchResult(**r) for r in results],
        count=len(results)
    )
