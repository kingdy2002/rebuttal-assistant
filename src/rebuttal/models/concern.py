from pydantic import BaseModel
from enum import Enum


class ConcernCategory(str, Enum):
    NOVELTY = "novelty"
    SOUNDNESS = "soundness"
    CLARITY = "clarity"
    EXPERIMENT = "experiment"
    COMPARISON = "comparison"
    THEORY = "theory"
    WRITING = "writing"
    REPRODUCIBILITY = "reproducibility"
    OTHER = "other"


class ConcernSeverity(str, Enum):
    CRITICAL = "critical"
    MAJOR = "major"
    MINOR = "minor"
    CLARIFICATION = "clarification"


class ConcernStatus(str, Enum):
    NOT_STARTED = "not_started"
    DRAFTED = "drafted"
    EVALUATED = "evaluated"
    IMPROVED = "improved"
    FINALIZED = "finalized"


class Concern(BaseModel):
    id: str                                         # "R1-W2" or "R1-Q1"
    reviewer_id: str                                # "R1"
    type: str                                       # "weakness" | "question"
    category: ConcernCategory = ConcernCategory.OTHER
    severity: ConcernSeverity = ConcernSeverity.MAJOR
    original_text: str = ""
    paraphrased: str = ""
    related_paper_sections: list[str] = []
    cross_reviewer_links: list[str] = []
    status: ConcernStatus = ConcernStatus.NOT_STARTED


class ConcernAnalysis(BaseModel):
    concerns: list[Concern] = []
    shared_concerns: list[dict] = []                # groups of cross-reviewer concerns
    priority_order: list[str] = []                  # concern IDs in priority order
    summary_statistics: dict = {}
