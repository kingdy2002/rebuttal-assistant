"""Word and character counting utilities."""

from ..storage.workspace import Workspace


def count_words(text: str) -> dict:
    """Count words and characters in text."""
    words = text.split()
    return {
        "words": len(words),
        "characters": len(text),
        "characters_no_spaces": len(text.replace(" ", "").replace("\n", "")),
    }


def count_all_responses(workspace: Workspace) -> dict:
    """Count words for all responses in the workspace."""
    concerns = workspace.load_all_concerns()
    results = {}
    total_words = 0

    by_reviewer: dict[str, list] = {}
    for c in concerns:
        by_reviewer.setdefault(c.reviewer_id, []).append(c)

    for rid in sorted(by_reviewer.keys()):
        reviewer_total = 0
        results[rid] = {}

        for concern in by_reviewer[rid]:
            cid = concern.id.split("-")[-1]
            text = workspace.load_response_text(rid, cid)
            wc = count_words(text)
            results[rid][cid] = wc
            reviewer_total += wc["words"]

        results[rid]["_total"] = reviewer_total
        total_words += reviewer_total

    results["_grand_total"] = total_words
    return results
