"""Parse a rebuttal .docx document containing reviews + rebuttal drafts."""

import re
from pathlib import Path

from docx import Document

from ..models.review import Review, ReviewSet, ReviewerSentiment
from ..models.concern import Concern, ConcernAnalysis


# Patterns to detect reviewer sections
REVIEWER_PATTERNS = [
    r"(?:reviewer|리뷰어|Review)\s*#?\s*(\d+)",
    r"R(\d+)",
    r"(?:Reviewer|reviewer)\s+([A-Za-z0-9]+)",
]

# Patterns to detect review sub-sections
SECTION_PATTERNS = {
    "summary": [r"summary", r"요약", r"main review"],
    "strengths": [r"strengths?", r"장점", r"pros?"],
    "weaknesses": [r"weaknesses?", r"단점", r"cons?", r"concerns?"],
    "questions": [r"questions?", r"질문"],
    "rating": [r"rating", r"score", r"평점"],
    "confidence": [r"confidence", r"신뢰도"],
}

# Patterns to detect rebuttal response sections
REBUTTAL_PATTERNS = [
    r"(?:response|rebuttal|답변|응답|reply)",
    r"(?:our response|author response|우리의 답변)",
    r"(?:A:|Author:)",
]


def parse_rebuttal_docx(docx_path: str | Path) -> dict:
    """Parse a .docx rebuttal document.

    Expected structure (flexible):
    - Reviewer sections (Reviewer 1, Reviewer 2, ...)
    - Each reviewer section contains:
      - Review content (weaknesses, questions, etc.)
      - Rebuttal draft responses (if any)

    Returns:
        {
            "review_set": ReviewSet,
            "drafts": {
                "R1": {"W1": "draft text...", "Q1": "draft text..."},
                "R2": {...},
            },
            "raw_sections": [...],
        }
    """
    doc = Document(docx_path)

    # Extract all text with paragraph-level info
    paragraphs = []
    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            paragraphs.append({
                "text": text,
                "style": para.style.name if para.style else "",
                "bold": any(run.bold for run in para.runs if run.bold is not None),
                "level": _get_heading_level(para),
            })

    # Also extract from tables (common in rebuttal docs)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    text = para.text.strip()
                    if text:
                        paragraphs.append({
                            "text": text,
                            "style": para.style.name if para.style else "",
                            "bold": any(run.bold for run in para.runs if run.bold is not None),
                            "level": 0,
                            "in_table": True,
                        })

    # Split into reviewer sections
    reviewer_sections = _split_into_reviewer_sections(paragraphs)

    # Parse each reviewer section
    reviews = []
    drafts = {}

    for rid, section_paras in reviewer_sections.items():
        review, reviewer_drafts = _parse_reviewer_section(rid, section_paras)
        reviews.append(review)
        if reviewer_drafts:
            drafts[rid] = reviewer_drafts

    review_set = ReviewSet(reviews=reviews)

    return {
        "review_set": review_set,
        "drafts": drafts,
        "raw_text": "\n".join(p["text"] for p in paragraphs),
    }


def _get_heading_level(para) -> int:
    """Get heading level from paragraph style."""
    style_name = para.style.name if para.style else ""
    if "Heading" in style_name:
        m = re.search(r"(\d+)", style_name)
        return int(m.group(1)) if m else 1
    return 0


def _split_into_reviewer_sections(paragraphs: list[dict]) -> dict[str, list[dict]]:
    """Split paragraphs into sections by reviewer."""
    sections: dict[str, list[dict]] = {}
    current_reviewer = None
    current_paras: list[dict] = []

    for para in paragraphs:
        text = para["text"]
        reviewer_id = _detect_reviewer(text, para)

        if reviewer_id:
            if current_reviewer and current_paras:
                sections[current_reviewer] = current_paras
            current_reviewer = reviewer_id
            current_paras = [para]
        elif current_reviewer:
            current_paras.append(para)
        # else: content before any reviewer section (e.g., title)

    if current_reviewer and current_paras:
        sections[current_reviewer] = current_paras

    # If no reviewer sections detected, treat entire doc as single reviewer
    if not sections:
        sections["R1"] = paragraphs

    return sections


def _detect_reviewer(text: str, para: dict) -> str | None:
    """Detect if a paragraph is a reviewer heading."""
    # Only consider headings or bold text as potential reviewer headers
    is_heading = para.get("level", 0) > 0 or para.get("bold", False)

    for pattern in REVIEWER_PATTERNS:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            num_or_id = m.group(1)
            if num_or_id.isdigit():
                return f"R{num_or_id}"
            return f"R{num_or_id}"

    return None


def _parse_reviewer_section(reviewer_id: str, paragraphs: list[dict]) -> tuple[Review, dict]:
    """Parse a single reviewer section into Review + draft responses.

    Returns (Review, drafts_dict) where drafts_dict = {"W1": "text", "Q1": "text", ...}
    """
    # Detect sub-sections within this reviewer's content
    current_section = "unknown"
    is_rebuttal = False

    weaknesses = []
    questions = []
    strengths = []
    summary_parts = []
    rating = None
    confidence = None
    raw_parts = []

    drafts: dict[str, str] = {}
    current_weakness_idx = 0
    current_question_idx = 0
    current_draft_parts: list[str] = []
    current_concern_key = ""

    for para in paragraphs:
        text = para["text"]
        raw_parts.append(text)

        # Check for section headers
        detected_section = _detect_section(text)
        if detected_section:
            # Save any pending draft
            if current_concern_key and current_draft_parts:
                drafts[current_concern_key] = "\n".join(current_draft_parts).strip()
                current_draft_parts = []

            current_section = detected_section
            is_rebuttal = False
            continue

        # Check if this is a rebuttal/response marker
        if _is_rebuttal_marker(text):
            is_rebuttal = True
            continue

        # Handle content based on current section and rebuttal state
        if current_section == "weaknesses":
            if is_rebuttal:
                current_draft_parts.append(text)
            else:
                # New weakness point
                if _is_new_point(text):
                    current_weakness_idx += 1
                    current_concern_key = f"W{current_weakness_idx}"
                    weaknesses.append(_clean_point(text))
                    current_draft_parts = []
                    is_rebuttal = False
                elif weaknesses:
                    weaknesses[-1] += " " + text
                else:
                    current_weakness_idx += 1
                    current_concern_key = f"W{current_weakness_idx}"
                    weaknesses.append(text)

        elif current_section == "questions":
            if is_rebuttal:
                current_draft_parts.append(text)
            else:
                if _is_new_point(text):
                    current_question_idx += 1
                    current_concern_key = f"Q{current_question_idx}"
                    questions.append(_clean_point(text))
                    current_draft_parts = []
                    is_rebuttal = False
                elif questions:
                    questions[-1] += " " + text
                else:
                    current_question_idx += 1
                    current_concern_key = f"Q{current_question_idx}"
                    questions.append(text)

        elif current_section == "strengths":
            if not is_rebuttal:
                strengths.append(text)

        elif current_section == "summary":
            summary_parts.append(text)

        elif current_section == "rating":
            rating = _extract_number(text)

        elif current_section == "confidence":
            confidence = _extract_number(text)

    # Save last pending draft
    if current_concern_key and current_draft_parts:
        drafts[current_concern_key] = "\n".join(current_draft_parts).strip()

    review = Review(
        reviewer_id=reviewer_id,
        rating=rating,
        confidence=confidence,
        summary="\n".join(summary_parts),
        strengths=strengths,
        weaknesses=weaknesses,
        questions=questions,
        raw_text="\n".join(raw_parts),
    )

    return review, drafts


def _detect_section(text: str) -> str | None:
    """Detect if text is a section header."""
    lower = text.lower().strip()
    # Remove common prefixes like bullets, numbers
    cleaned = re.sub(r"^[\d.)\-*#]+\s*", "", lower)

    for section, patterns in SECTION_PATTERNS.items():
        for pattern in patterns:
            if re.match(rf"^{pattern}\s*[:：]?\s*$", cleaned) or re.match(rf"^{pattern}$", cleaned):
                return section
    return None


def _is_rebuttal_marker(text: str) -> bool:
    """Check if text indicates the start of a rebuttal response."""
    lower = text.lower().strip()
    for pattern in REBUTTAL_PATTERNS:
        if re.search(pattern, lower):
            return True
    return False


def _is_new_point(text: str) -> bool:
    """Check if text starts a new bullet/numbered point."""
    return bool(re.match(r"^\s*(?:\d+[.)]\s|[-*]\s|[•]\s|W\d+|Q\d+)", text))


def _clean_point(text: str) -> str:
    """Remove bullet/number prefix from a point."""
    return re.sub(r"^\s*(?:\d+[.)]\s*|[-*]\s*|[•]\s*|W\d+[.:]\s*|Q\d+[.:]\s*)", "", text).strip()


def _extract_number(text: str) -> float | None:
    """Extract a number from text like '5: marginally below'."""
    m = re.search(r"(\d+(?:\.\d+)?)", text)
    return float(m.group(1)) if m else None
