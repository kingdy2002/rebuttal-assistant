"""Parse OpenReview reviews from JSON or structured text."""

import re
from typing import Optional

from ..models.review import Review, ReviewSet, ReviewerSentiment


# Heading patterns for OpenReview review sections
SECTION_HEADINGS = {
    "summary": [r"summary", r"main review", r"brief summary"],
    "strengths": [r"strengths?", r"pros?", r"positive"],
    "weaknesses": [r"weaknesses?", r"cons?", r"negative", r"concerns?"],
    "questions": [r"questions?", r"clarification"],
    "suggestions": [r"suggestions?", r"minor"],
}


def parse_review_json(data: dict, reviewer_id: str = "") -> Review:
    """Parse a single review from OpenReview JSON format."""
    content = data.get("content", data)

    # OpenReview v2 format
    def _get(key: str) -> str:
        val = content.get(key, "")
        if isinstance(val, dict):
            return val.get("value", "")
        return str(val) if val else ""

    summary = _get("summary") or _get("main_review") or _get("review")
    strengths_text = _get("strengths") or _get("strength")
    weaknesses_text = _get("weaknesses") or _get("weakness")
    questions_text = _get("questions")

    rating_str = _get("rating") or _get("recommendation") or _get("overall")
    confidence_str = _get("confidence")

    return Review(
        reviewer_id=reviewer_id or data.get("id", ""),
        rating=_parse_number(rating_str),
        confidence=_parse_number(confidence_str),
        summary=summary,
        strengths=_split_points(strengths_text),
        weaknesses=_split_points(weaknesses_text),
        questions=_split_points(questions_text),
        suggestions=_split_points(_get("suggestions")),
        overall_sentiment=_infer_sentiment(_parse_number(rating_str)),
        raw_text=_get("review") or _get("main_review") or summary,
    )


def parse_review_text(text: str, reviewer_id: str = "R1") -> Review:
    """Parse a review from free-form text by detecting section headings."""
    sections = _split_by_headings(text)

    return Review(
        reviewer_id=reviewer_id,
        summary=sections.get("summary", ""),
        strengths=_split_points(sections.get("strengths", "")),
        weaknesses=_split_points(sections.get("weaknesses", "")),
        questions=_split_points(sections.get("questions", "")),
        suggestions=_split_points(sections.get("suggestions", "")),
        raw_text=text,
    )


def parse_review_set_json(data: dict) -> ReviewSet:
    """Parse a full set of reviews from OpenReview forum JSON."""
    reviews = []
    notes = data.get("notes", data.get("reviews", []))
    if isinstance(notes, list):
        for i, note in enumerate(notes):
            rid = f"R{i + 1}"
            reviews.append(parse_review_json(note, reviewer_id=rid))
    else:
        reviews.append(parse_review_json(data, reviewer_id="R1"))

    return ReviewSet(
        paper_title=data.get("title", data.get("content", {}).get("title", "")),
        venue=data.get("venue", ""),
        submission_id=data.get("id", data.get("forum", "")),
        reviews=reviews,
    )


def _split_points(text: str) -> list[str]:
    """Split text into individual bullet points."""
    if not text.strip():
        return []

    # Try splitting by numbered lists (1. 2. 3.) or bullet points (- *)
    points = re.split(r"\n\s*(?:\d+[.)]\s*|[-*]\s+)", text)
    # Also try splitting by double newlines
    if len(points) <= 1:
        points = re.split(r"\n\s*\n", text)

    return [p.strip() for p in points if p.strip()]


def _split_by_headings(text: str) -> dict[str, str]:
    """Split free-form text by detected section headings."""
    result = {}
    lines = text.split("\n")
    current_section = "summary"
    current_lines: list[str] = []

    for line in lines:
        stripped = line.strip().lower()
        matched = False
        for section, patterns in SECTION_HEADINGS.items():
            for pattern in patterns:
                if re.match(rf"^[#*]*\s*{pattern}", stripped):
                    if current_lines:
                        result[current_section] = "\n".join(current_lines).strip()
                    current_section = section
                    current_lines = []
                    matched = True
                    break
            if matched:
                break
        if not matched:
            current_lines.append(line)

    if current_lines:
        result[current_section] = "\n".join(current_lines).strip()

    return result


def _parse_number(s: str) -> Optional[float]:
    """Extract a number from a string like '5: marginally below' or '3/5'."""
    if not s:
        return None
    m = re.match(r"(\d+(?:\.\d+)?)", s.strip())
    return float(m.group(1)) if m else None


def _infer_sentiment(rating: Optional[float]) -> ReviewerSentiment:
    if rating is None:
        return ReviewerSentiment.NEUTRAL
    if rating >= 7:
        return ReviewerSentiment.POSITIVE
    if rating >= 5:
        return ReviewerSentiment.MIXED
    return ReviewerSentiment.NEGATIVE
