from pydantic import BaseModel
from enum import Enum
from typing import Optional


class ReviewerSentiment(str, Enum):
    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"
    MIXED = "mixed"


class Review(BaseModel):
    reviewer_id: str
    rating: Optional[float] = None
    confidence: Optional[float] = None
    summary: str = ""
    strengths: list[str] = []
    weaknesses: list[str] = []
    questions: list[str] = []
    suggestions: list[str] = []
    overall_sentiment: ReviewerSentiment = ReviewerSentiment.NEUTRAL
    raw_text: str = ""
    source_url: Optional[str] = None


class ReviewSet(BaseModel):
    paper_title: str = ""
    venue: str = ""
    submission_id: str = ""
    reviews: list[Review] = []
    meta_review: Optional[str] = None
    decision: Optional[str] = None
