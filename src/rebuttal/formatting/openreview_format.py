"""Format responses into OpenReview-compatible markdown."""

from ..storage.workspace import Workspace


def format_rebuttal(workspace: Workspace) -> str:
    """Combine all per-reviewer responses into final rebuttal text."""
    concerns = workspace.load_all_concerns()
    strategy = workspace.load_strategy()

    # Group concerns by reviewer
    by_reviewer: dict[str, list] = {}
    for c in concerns:
        by_reviewer.setdefault(c.reviewer_id, []).append(c)

    parts = []

    # Common opening
    if strategy and strategy.common_opening:
        parts.append(strategy.common_opening)
        parts.append("")

    for rid in sorted(by_reviewer.keys()):
        reviewer_concerns = by_reviewer[rid]
        parts.append(f"## Response to {rid}")
        parts.append("")

        for concern in reviewer_concerns:
            cid = concern.id.split("-")[-1]  # "R1-W2" -> "W2"
            response_text = workspace.load_response_text(rid, cid)

            label = "Weakness" if concern.type == "weakness" else "Question"
            idx = cid[1:]  # "W2" -> "2"

            parts.append(f"### {label} {idx}")
            if concern.original_text:
                # Quote the original concern
                quoted = "> " + concern.original_text.replace("\n", "\n> ")
                parts.append(quoted)
                parts.append("")

            if response_text.strip():
                parts.append(response_text.strip())
            else:
                parts.append("*[Response not yet written]*")

            parts.append("")

    # Common response (if exists)
    common = workspace.load_response_text("common", "response")
    if common.strip():
        parts.append("## Common Response to All Reviewers")
        parts.append("")
        parts.append(common.strip())
        parts.append("")

    return "\n".join(parts)
