from pydantic import BaseModel
from typing import Optional


class ResponseSection(BaseModel):
    concern_id: str
    concern_quote: str = ""
    response_text: str = ""
    evidence_references: list[str] = []
    tone_flags: list[str] = []


class Response(BaseModel):
    reviewer_id: str
    version: int = 1
    strategy_version: int = 1
    sections: list[ResponseSection] = []
    opening: Optional[str] = None
    closing: Optional[str] = None
    word_count: int = 0
    formatted_text: str = ""


class ResponseEvaluation(BaseModel):
    response_id: str
    response_version: int = 1
    tone_score: float = 0.0
    persuasiveness_score: float = 0.0
    completeness_score: float = 0.0
    factual_accuracy_notes: list[str] = []
    improvement_suggestions: list[str] = []
    overall_assessment: str = ""
