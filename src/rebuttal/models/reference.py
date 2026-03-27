from pydantic import BaseModel
from typing import Optional


class ExtractedPattern(BaseModel):
    reference_id: str
    structure_patterns: list[str] = []
    tone_patterns: list[str] = []
    argument_patterns: list[str] = []
    format_patterns: list[str] = []
    example_excerpts: list[str] = []


class ReferenceRebuttal(BaseModel):
    id: str
    source: str                         # file path or URL
    venue: str = ""
    description: str = ""
    raw_text: str = ""
    is_active: bool = True
    patterns: Optional[ExtractedPattern] = None


class PatternCollection(BaseModel):
    patterns: list[ExtractedPattern] = []
    merged_guidelines: str = ""
