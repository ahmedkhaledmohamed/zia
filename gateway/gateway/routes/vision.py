"""
Vision API Route - M8.3: Image Analysis

Endpoints for analyzing images using vision-capable LLMs.
Supports recipe identification, pantry scanning, and menu parsing.
"""

import base64

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from typing import Optional

from gateway.auth.dependencies import get_current_user
from gateway.deps import get_db

router = APIRouter(prefix="/vision", tags=["vision"])

MAX_IMAGE_SIZE = 5 * 1024 * 1024  # 5 MB

ANALYSIS_PROMPTS = {
    "recipe": {
        "system": "You are a culinary expert. Identify the dish and provide a recipe.",
        "user": "Identify this dish. Provide: name, servings, prep time, ingredients, steps.",
    },
    "pantry": {
        "system": "You are a kitchen inventory assistant.",
        "user": (
            "List every food item visible. Group by category "
            "(produce, dairy, protein, grains, condiments)."
        ),
    },
    "menu": {
        "system": "You are a school menu parser.",
        "user": "Extract the lunch menu. For each day: main dish, sides, drink.",
    },
}

VALID_TYPES = list(ANALYSIS_PROMPTS.keys())


class VisionResponse(BaseModel):
    analysis_type: str
    status: str
    message: str
    image_size_bytes: int


@router.post("/analyze", response_model=VisionResponse)
async def analyze_image(
    image: UploadFile = File(...),
    analysis_type: str = Form(...),
    context: str = Form(""),
    user_id: int = Depends(get_current_user),
    db=Depends(get_db),
):
    """Analyze an uploaded image using a vision-capable LLM.

    Accepts multipart/form-data with an image file and analysis type.
    Supported types: recipe, pantry, menu.

    Note: Vision analysis requires a commercial API key for a vision-capable
    model (GPT-4o or Claude). The endpoint validates the request and returns
    a structured placeholder until a commercial key is configured.
    """
    if analysis_type not in ANALYSIS_PROMPTS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid analysis_type. Use one of: {VALID_TYPES}",
        )

    image_data = await image.read()
    if len(image_data) > MAX_IMAGE_SIZE:
        raise HTTPException(status_code=413, detail="Image too large. Maximum 5MB.")

    base64_image = base64.b64encode(image_data).decode("utf-8")
    mime_type = image.content_type or "image/jpeg"

    config = ANALYSIS_PROMPTS[analysis_type]

    # Build vision message (OpenAI-compatible format) for future use
    _messages = [
        {"role": "system", "content": config["system"]},
        {
            "role": "user",
            "content": [
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:{mime_type};base64,{base64_image}"},
                },
                {"type": "text", "text": f"{config['user']} {context}".strip()},
            ],
        },
    ]

    # Groq does not support vision yet. Return structured response indicating
    # that a vision-capable model is required until a commercial key is available.
    return VisionResponse(
        analysis_type=analysis_type,
        status="vision_model_required",
        message=(
            "Image analysis requires a vision-capable model (GPT-4o or Claude). "
            "Enable a commercial API key to use this feature."
        ),
        image_size_bytes=len(image_data),
    )
