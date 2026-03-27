from pydantic import BaseModel
from typing import Optional


class ArgumentTheme(BaseModel):
    theme_id: str
    title: str
    addresses_concerns: list[str] = []      # concern IDs
    key_points: list[str] = []
    evidence_type: str = "clarification"    # "existing_results" | "new_experiment" | "clarification"
    evidence_details: str = ""
    priority: int = 0


class Strategy(BaseModel):
    version: int = 1
    overall_approach: str = ""
    themes: list[ArgumentTheme] = []
    tone_guidance: str = ""
    common_opening: Optional[str] = None
    concern_to_theme_map: dict[str, str] = {}   # concern_id -> theme_id
    unaddressed_concerns: list[str] = []


class StrategyEvaluation(BaseModel):
    version: int = 1
    strategy_version: int = 1
    coverage_score: float = 0.0
    persuasiveness_score: float = 0.0
    feasibility_score: float = 0.0
    gaps: list[str] = []
    suggestions: list[str] = []
    overall_assessment: str = ""
