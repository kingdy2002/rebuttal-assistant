"""Check completeness of responses against all concerns."""

from pathlib import Path

from ..models.concern import Concern, ConcernStatus
from ..storage.workspace import Workspace


def check_completeness(workspace: Workspace) -> dict:
    """Check which concerns have been addressed with responses.

    Returns a report dict with addressed/unaddressed concerns
    and stale responses (strategy version mismatch).
    """
    concerns = workspace.load_all_concerns()
    strategy = workspace.load_strategy()
    if not strategy:
        strategy_version = 0
    elif isinstance(strategy, dict):
        strategy_version = strategy.get("version", 0)
    else:
        strategy_version = strategy.version

    addressed = []
    not_started = []
    in_progress = []
    stale = []

    def _get(obj, field, default=""):
        return obj.get(field, default) if isinstance(obj, dict) else getattr(obj, field, default)

    for concern in concerns:
        rid = _get(concern, "reviewer_id")
        concern_id = _get(concern, "id", "")
        cid = concern_id.split("-")[-1]  # "R1-W2" -> "W2"

        response_text = workspace.load_response_text(rid, cid)
        meta = workspace.load_response_meta(rid)
        resp_strategy_version = meta.get("strategy_version", 0)

        if not response_text.strip():
            not_started.append(concern_id)
        else:
            if strategy_version > 0 and resp_strategy_version < strategy_version:
                stale.append({
                    "concern_id": concern_id,
                    "response_strategy_version": resp_strategy_version,
                    "current_strategy_version": strategy_version,
                })

            status = _get(concern, "status", "")
            if isinstance(status, str):
                is_done = status in ("finalized", "improved")
            else:
                is_done = status in (ConcernStatus.FINALIZED, ConcernStatus.IMPROVED)

            if is_done:
                addressed.append(concern_id)
            else:
                in_progress.append(concern_id)

    total = len(concerns)
    return {
        "total_concerns": total,
        "addressed": addressed,
        "addressed_count": len(addressed),
        "in_progress": in_progress,
        "in_progress_count": len(in_progress),
        "not_started": not_started,
        "not_started_count": len(not_started),
        "stale_responses": stale,
        "stale_count": len(stale),
        "completion_rate": len(addressed) / total if total > 0 else 0,
        "strategy_version": strategy_version,
    }
