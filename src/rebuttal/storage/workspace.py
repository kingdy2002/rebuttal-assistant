"""Workspace manager: reads/writes all JSON/MD files in workspace/."""

import json
import logging
from pathlib import Path
from typing import Optional, TypeVar, Type

from pydantic import BaseModel

from ..models.review import ReviewSet
from ..models.concern import Concern, ConcernAnalysis
from ..models.strategy import Strategy, StrategyEvaluation
from ..models.response import Response, ResponseEvaluation

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


def _safe_load(model: Type[T], data: dict) -> T | dict:
    """Try to load data into a Pydantic model, return raw dict on failure."""
    try:
        return model(**data)
    except Exception as e:
        logger.warning(f"Failed to validate {model.__name__}: {e}")
        return data
from ..models.experiment import ExperimentPlan
from ..models.reference import ReferenceRebuttal, PatternCollection


class Workspace:
    def __init__(self, root: Path | str = "workspace"):
        self.root = Path(root)
        self._ensure_dirs()

    def _ensure_dirs(self):
        for d in [
            "reviews", "concerns", "responses", "evaluations",
            "debates", "references", "output", "versions",
        ]:
            (self.root / d).mkdir(parents=True, exist_ok=True)

    # ── helpers ──

    def _read_json(self, path: Path) -> dict:
        if not path.exists():
            return {}
        return json.loads(path.read_text(encoding="utf-8"))

    def _write_json(self, path: Path, data: dict):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def _read_md(self, path: Path) -> str:
        if not path.exists():
            return ""
        return path.read_text(encoding="utf-8")

    def _write_md(self, path: Path, text: str):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    # ── paper ──

    def save_paper(self, data: dict):
        self._write_json(self.root / "paper.json", data)

    def load_paper(self) -> dict:
        return self._read_json(self.root / "paper.json")

    # ── reviews ──

    def save_review_set(self, review_set: ReviewSet):
        self._write_json(self.root / "reviews.json", review_set.model_dump())
        for review in review_set.reviews:
            self._write_json(
                self.root / "reviews" / f"{review.reviewer_id}.json",
                review.model_dump(),
            )

    def load_review_set(self) -> Optional[ReviewSet | dict]:
        data = self._read_json(self.root / "reviews.json")
        return _safe_load(ReviewSet, data) if data else None

    # ── concerns ──

    def save_concern(self, concern: Concern):
        reviewer_dir = self.root / "concerns" / concern.reviewer_id
        reviewer_dir.mkdir(parents=True, exist_ok=True)
        prefix = "W" if concern.type == "weakness" else "Q"
        idx = concern.id.split("-")[-1]  # e.g., "R1-W2" -> "W2"
        filename = f"{idx}.json"
        self._write_json(reviewer_dir / filename, concern.model_dump())

    def save_concerns(self, concerns: list[Concern]):
        for c in concerns:
            self.save_concern(c)

    def save_concern_analysis(self, analysis: ConcernAnalysis):
        self._write_json(self.root / "analysis.json", analysis.model_dump())
        self.save_concerns(analysis.concerns)

    def load_concern(self, reviewer_id: str, concern_id: str) -> Optional[Concern | dict]:
        path = self.root / "concerns" / reviewer_id / f"{concern_id}.json"
        data = self._read_json(path)
        return _safe_load(Concern, data) if data else None

    def load_all_concerns(self) -> list:
        concerns = []
        concerns_dir = self.root / "concerns"
        if not concerns_dir.exists():
            return concerns
        for reviewer_dir in sorted(concerns_dir.iterdir()):
            if not reviewer_dir.is_dir():
                continue
            for f in sorted(reviewer_dir.glob("*.json")):
                if f.name == "shared_concerns.json":
                    continue
                data = self._read_json(f)
                if data:
                    concerns.append(_safe_load(Concern, data))
        return concerns

    def load_concern_analysis(self) -> Optional[ConcernAnalysis | dict]:
        data = self._read_json(self.root / "analysis.json")
        return _safe_load(ConcernAnalysis, data) if data else None

    # ── strategy ──

    def save_strategy(self, strategy: Strategy):
        self._write_json(self.root / "strategy.json", strategy.model_dump())

    def load_strategy(self) -> Optional[Strategy | dict]:
        data = self._read_json(self.root / "strategy.json")
        return _safe_load(Strategy, data) if data else None

    def save_strategy_eval(self, eval_: StrategyEvaluation):
        self._write_json(self.root / "strategy_eval.json", eval_.model_dump())

    def load_strategy_eval(self) -> Optional[StrategyEvaluation | dict]:
        data = self._read_json(self.root / "strategy_eval.json")
        return _safe_load(StrategyEvaluation, data) if data else None

    # ── responses ──

    def save_response_text(self, reviewer_id: str, concern_id: str, text: str):
        path = self.root / "responses" / reviewer_id / f"{concern_id}.md"
        self._write_md(path, text)

    def load_response_text(self, reviewer_id: str, concern_id: str) -> str:
        path = self.root / "responses" / reviewer_id / f"{concern_id}.md"
        return self._read_md(path)

    def save_response_meta(self, reviewer_id: str, meta: dict):
        path = self.root / "responses" / reviewer_id / "meta.json"
        self._write_json(path, meta)

    def load_response_meta(self, reviewer_id: str) -> dict:
        path = self.root / "responses" / reviewer_id / "meta.json"
        return self._read_json(path)

    def save_response_eval(self, reviewer_id: str, concern_id: str, eval_: ResponseEvaluation):
        path = self.root / "evaluations" / reviewer_id / f"{concern_id}_eval.json"
        self._write_json(path, eval_.model_dump())

    def load_response_eval(self, reviewer_id: str, concern_id: str) -> Optional[ResponseEvaluation | dict]:
        path = self.root / "evaluations" / reviewer_id / f"{concern_id}_eval.json"
        data = self._read_json(path)
        return _safe_load(ResponseEvaluation, data) if data else None

    # ── debates ──

    def save_debate(self, reviewer_id: str, concern_id: str, debate: dict):
        path = self.root / "debates" / f"{reviewer_id}_{concern_id}_debate.json"
        self._write_json(path, debate)

    def load_debate(self, reviewer_id: str, concern_id: str) -> dict:
        path = self.root / "debates" / f"{reviewer_id}_{concern_id}_debate.json"
        return self._read_json(path)

    # ── experiments ──

    def save_experiment_plan(self, plan: ExperimentPlan):
        self._write_json(self.root / "experiments.json", plan.model_dump())

    def load_experiment_plan(self) -> Optional[ExperimentPlan | dict]:
        data = self._read_json(self.root / "experiments.json")
        return _safe_load(ExperimentPlan, data) if data else None

    # ── references ──

    def save_reference(self, ref: ReferenceRebuttal):
        path = self.root / "references" / f"{ref.id}.json"
        self._write_json(path, ref.model_dump())

    def load_references(self) -> list[ReferenceRebuttal]:
        refs = []
        ref_dir = self.root / "references"
        for f in sorted(ref_dir.glob("ref_*.json")):
            data = self._read_json(f)
            if data:
                try:
                    refs.append(ReferenceRebuttal(**data))
                except Exception:
                    # If schema doesn't match, load with raw data only
                    safe = {
                        "id": data.get("id", f.stem),
                        "source": data.get("source", ""),
                        "description": data.get("description", ""),
                        "raw_text": data.get("raw_text", ""),
                        "is_active": data.get("is_active", True),
                    }
                    refs.append(ReferenceRebuttal(**safe))
        return refs

    def save_pattern_collection(self, collection: PatternCollection):
        path = self.root / "references" / "patterns_merged.json"
        self._write_json(path, collection.model_dump())

    def load_pattern_collection(self) -> Optional[PatternCollection | dict]:
        path = self.root / "references" / "patterns_merged.json"
        data = self._read_json(path)
        return _safe_load(PatternCollection, data) if data else None

    # ── output ──

    def save_final_rebuttal(self, text: str):
        self._write_md(self.root / "output" / "final_rebuttal.md", text)

    def load_final_rebuttal(self) -> str:
        return self._read_md(self.root / "output" / "final_rebuttal.md")

    # ── status overview ──

    def get_status(self) -> dict:
        """Return overview of current workspace state."""
        concerns = self.load_all_concerns()
        strategy = self.load_strategy()
        refs = self.load_references()

        # count responses
        response_count = 0
        responses_dir = self.root / "responses"
        if responses_dir.exists():
            for rd in responses_dir.iterdir():
                if rd.is_dir():
                    response_count += len(list(rd.glob("*.md")))

        # Handle strategy being either a Model or a raw dict
        strategy_version = 0
        if strategy:
            strategy_version = getattr(strategy, "version", None) or (strategy.get("version", 0) if isinstance(strategy, dict) else 0)

        return {
            "paper_loaded": (self.root / "paper.json").exists(),
            "reviews_loaded": (self.root / "reviews.json").exists(),
            "total_concerns": len(concerns),
            "concerns_by_status": _count_by(concerns, "status"),
            "concerns_by_reviewer": _count_by(concerns, "reviewer_id"),
            "strategy_version": strategy_version,
            "responses_written": response_count,
            "references_count": len(refs),
            "active_references": sum(1 for r in refs if _get_field(r, "is_active", True)),
        }


def _get_field(obj, field: str, default=None):
    """Get a field from either a Pydantic model or a dict."""
    if isinstance(obj, dict):
        return obj.get(field, default)
    return getattr(obj, field, default)


def _count_by(items: list, field: str) -> dict:
    counts: dict[str, int] = {}
    for item in items:
        val = _get_field(item, field, "unknown")
        # Convert enum to string if needed
        if hasattr(val, "value"):
            val = val.value
        counts[str(val)] = counts.get(str(val), 0) + 1
    return counts
