"""Structurally extract concerns from parsed reviews."""

from ..models.review import Review, ReviewSet
from ..models.concern import Concern, ConcernAnalysis


def extract_concerns(review_set: ReviewSet) -> ConcernAnalysis:
    """Extract individual concerns from all reviews.

    This does structural extraction only (splitting weaknesses/questions).
    Severity/category classification is done by Claude Code via /review-analyze.
    """
    concerns: list[Concern] = []

    for review in review_set.reviews:
        rid = review.reviewer_id

        # Extract weaknesses
        for i, text in enumerate(review.weaknesses, 1):
            concern_id = f"W{i}"
            concerns.append(Concern(
                id=f"{rid}-{concern_id}",
                reviewer_id=rid,
                type="weakness",
                original_text=text,
            ))

        # Extract questions
        for i, text in enumerate(review.questions, 1):
            concern_id = f"Q{i}"
            concerns.append(Concern(
                id=f"{rid}-{concern_id}",
                reviewer_id=rid,
                type="question",
                original_text=text,
            ))

    # Build summary statistics
    stats = {
        "total": len(concerns),
        "weaknesses": sum(1 for c in concerns if c.type == "weakness"),
        "questions": sum(1 for c in concerns if c.type == "question"),
        "by_reviewer": {},
    }
    for c in concerns:
        if c.reviewer_id not in stats["by_reviewer"]:
            stats["by_reviewer"][c.reviewer_id] = {"weaknesses": 0, "questions": 0}
        key = "weaknesses" if c.type == "weakness" else "questions"
        stats["by_reviewer"][c.reviewer_id][key] += 1

    return ConcernAnalysis(
        concerns=concerns,
        priority_order=[c.id for c in concerns],
        summary_statistics=stats,
    )
