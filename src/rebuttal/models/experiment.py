from pydantic import BaseModel


class Experiment(BaseModel):
    id: str
    title: str
    addresses_concerns: list[str] = []
    description: str = ""
    expected_outcome: str = ""
    difficulty: str = "medium"      # "easy" | "medium" | "hard"
    priority: int = 0
    status: str = "planned"         # "planned" | "running" | "completed" | "skipped"
    results: str = ""


class ExperimentPlan(BaseModel):
    experiments: list[Experiment] = []
    rationale: str = ""
