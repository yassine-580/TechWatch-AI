import logging
from functools import lru_cache
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.ai.local_classifier import LocalArticleClassifier


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/ai",
    tags=["Machine Learning"],
)


class MLClassificationRequest(BaseModel):

    title: str = Field(min_length=1, max_length=1000)

    content: str = Field(default="", max_length=100000)

    model_version: Literal["v1", "v2", "v3"] = "v3"


@lru_cache(maxsize=3)
def get_classifier(version: str):

    classifier = LocalArticleClassifier(version=version)

    classifier.load()

    return classifier


@router.post("/classify-local")
def classify_local(payload: MLClassificationRequest):

    if not payload.title.strip():
        raise HTTPException(
            status_code=422,
            detail="Title is required.",
        )

    try:

        classifier = get_classifier(
            payload.model_version
        )

        return classifier.classify(
            payload.title,
            payload.content,
        )

    except Exception:

        logger.exception("Local classification failed.")

        raise HTTPException(
            status_code=503,
            detail="Local ML classifier unavailable.",
        )
