"""Grocery delivery integration routes — M5.4.

Formats grocery lists for Instacart with affiliate tracking.
"""
from typing import Optional, List
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from gateway.auth.dependencies import get_current_user
from gateway.services.instacart import (
    build_instacart_url,
    format_items_for_instacart,
    build_fallback_share_text,
    get_affiliate_params,
)
from gateway.services import analytics

router = APIRouter(prefix="/grocery", tags=["grocery"])


class GroceryItemIn(BaseModel):
    name: str
    quantity: Optional[str] = ""
    category: Optional[str] = "Other"


class InstacartFormatRequest(BaseModel):
    artifact_id: Optional[int] = None
    items: List[GroceryItemIn]


class InstacartFormatResponse(BaseModel):
    instacart_url: str
    items: list
    affiliate_params: dict
    fallback_share_text: str


@router.post("/instacart-format", response_model=InstacartFormatResponse)
async def instacart_format(
    req: InstacartFormatRequest,
    user_id: int = Depends(get_current_user),
):
    """
    Format a grocery list for Instacart with affiliate tracking.

    Returns an Instacart URL, formatted items with search queries,
    affiliate params, and a plain-text fallback for copy/share.
    """
    items_raw = [item.model_dump() for item in req.items]

    instacart_url = build_instacart_url(items_raw)
    formatted_items = format_items_for_instacart(items_raw)
    fallback_text = build_fallback_share_text(items_raw)
    affiliate = get_affiliate_params()

    # Analytics
    analytics.capture(user_id, "grocery_instacart_format", {
        "item_count": len(req.items),
        "artifact_id": req.artifact_id,
    })

    return InstacartFormatResponse(
        instacart_url=instacart_url,
        items=formatted_items,
        affiliate_params=affiliate,
        fallback_share_text=fallback_text,
    )
