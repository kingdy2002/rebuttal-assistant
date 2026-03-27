"""Rule-based tone analysis for rebuttal responses."""

import re

DEFENSIVE_PATTERNS = [
    (r"\bwe believe\b", "Consider: 'Our results demonstrate' instead of 'we believe'"),
    (r"\bwe disagree\b", "Consider: 'We respectfully clarify' instead of 'we disagree'"),
    (r"\bthe reviewer is wrong\b", "Avoid directly saying the reviewer is wrong"),
    (r"\bthe reviewer misunderstood\b", "Consider: 'We apologize for the confusion' or 'To clarify'"),
    (r"\bwe already\b", "Consider: 'As shown in Section X' instead of 'we already'"),
    (r"\bas we clearly\b", "Avoid 'clearly' — it can sound dismissive"),
]

AGGRESSIVE_PATTERNS = [
    (r"\bclearly\b", "The word 'clearly' can sound condescending"),
    (r"\bobviously\b", "'Obviously' implies the reviewer should have known"),
    (r"\btrivially\b", "'Trivially' minimizes the reviewer's concern"),
    (r"\bsimply\b", "'Simply' can sound dismissive of complexity"),
    (r"\bjust\b", "'Just' can minimize the effort or complexity"),
]

POSITIVE_PATTERNS = [
    (r"\bthank.*(reviewer|feedback|comment|suggestion)\b", "Good: Acknowledging the reviewer"),
    (r"\bwe appreciate\b", "Good: Showing appreciation"),
    (r"\bgreat point\b", "Good: Validating the reviewer's input"),
    (r"\bwe agree\b", "Good: Finding common ground"),
]


def check_tone(text: str) -> dict:
    """Analyze the tone of a response text.

    Returns:
        {
            "flags": [{"type": "defensive"|"aggressive"|"positive", "match": str, "suggestion": str, "line": int}],
            "summary": {"defensive": int, "aggressive": int, "positive": int},
            "overall": "good" | "needs_attention" | "problematic"
        }
    """
    flags = []
    lines = text.split("\n")

    for line_num, line in enumerate(lines, 1):
        for pattern, suggestion in DEFENSIVE_PATTERNS:
            for match in re.finditer(pattern, line, re.IGNORECASE):
                flags.append({
                    "type": "defensive",
                    "match": match.group(),
                    "suggestion": suggestion,
                    "line": line_num,
                })

        for pattern, suggestion in AGGRESSIVE_PATTERNS:
            for match in re.finditer(pattern, line, re.IGNORECASE):
                flags.append({
                    "type": "aggressive",
                    "match": match.group(),
                    "suggestion": suggestion,
                    "line": line_num,
                })

        for pattern, suggestion in POSITIVE_PATTERNS:
            for match in re.finditer(pattern, line, re.IGNORECASE):
                flags.append({
                    "type": "positive",
                    "match": match.group(),
                    "suggestion": suggestion,
                    "line": line_num,
                })

    summary = {
        "defensive": sum(1 for f in flags if f["type"] == "defensive"),
        "aggressive": sum(1 for f in flags if f["type"] == "aggressive"),
        "positive": sum(1 for f in flags if f["type"] == "positive"),
    }

    negative_count = summary["defensive"] + summary["aggressive"]
    if negative_count == 0:
        overall = "good"
    elif negative_count <= 2:
        overall = "needs_attention"
    else:
        overall = "problematic"

    return {"flags": flags, "summary": summary, "overall": overall}
