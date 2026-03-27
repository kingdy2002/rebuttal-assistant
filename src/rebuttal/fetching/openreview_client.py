"""Fetch reviews from OpenReview via API or scraping."""

import json
import re
from typing import Optional

import requests
from bs4 import BeautifulSoup

from ..models.review import ReviewSet
from ..parsing.review_parser import parse_review_set_json, parse_review_text


OPENREVIEW_API_V2 = "https://api2.openreview.net"


def fetch_reviews(url_or_id: str) -> ReviewSet:
    """Fetch reviews from OpenReview given a URL or forum ID.

    Tries API first, falls back to HTML scraping.
    """
    forum_id = _extract_forum_id(url_or_id)

    # Try API first
    try:
        return _fetch_via_api(forum_id)
    except Exception:
        pass

    # Fallback to scraping
    return _fetch_via_scraping(url_or_id if url_or_id.startswith("http") else
                                f"https://openreview.net/forum?id={forum_id}")


def _extract_forum_id(url_or_id: str) -> str:
    """Extract forum ID from URL like https://openreview.net/forum?id=xxx."""
    m = re.search(r"[?&]id=([^&]+)", url_or_id)
    return m.group(1) if m else url_or_id


def _fetch_via_api(forum_id: str) -> ReviewSet:
    """Fetch via OpenReview API v2."""
    # Get forum info
    resp = requests.get(
        f"{OPENREVIEW_API_V2}/notes",
        params={"forum": forum_id, "details": "replies"},
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()

    # Get replies (reviews)
    resp2 = requests.get(
        f"{OPENREVIEW_API_V2}/notes",
        params={"forum": forum_id, "trash": True},
        timeout=30,
    )
    resp2.raise_for_status()

    notes = resp2.json().get("notes", [])

    # Filter for official reviews
    reviews = []
    title = ""
    for note in notes:
        inv = note.get("invitation", "") or note.get("invitations", [""])[0]
        if "Official_Review" in inv or "Review" in inv.split("/")[-1]:
            reviews.append(note)
        if note.get("id") == forum_id:
            content = note.get("content", {})
            t = content.get("title", "")
            title = t.get("value", t) if isinstance(t, dict) else str(t)

    review_data = {"notes": reviews, "title": title, "id": forum_id}
    return parse_review_set_json(review_data)


def _fetch_via_scraping(url: str) -> ReviewSet:
    """Fallback: scrape the OpenReview HTML page."""
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    title = ""
    title_el = soup.select_one("h2.citation_title, .note_content_title")
    if title_el:
        title = title_el.get_text(strip=True)

    # Try to find embedded JSON data
    reviews = []
    for script in soup.find_all("script"):
        text = script.string or ""
        if "Official_Review" in text or '"review"' in text:
            # Try to parse JSON from script tags
            try:
                m = re.search(r"\{.*Official_Review.*\}", text, re.DOTALL)
                if m:
                    data = json.loads(m.group())
                    reviews.append(data)
            except (json.JSONDecodeError, AttributeError):
                pass

    if reviews:
        return parse_review_set_json({"notes": reviews, "title": title})

    # Last resort: extract review text blocks from HTML
    review_divs = soup.select(".note_content, .reply")
    parsed_reviews = []
    for i, div in enumerate(review_divs):
        text = div.get_text("\n", strip=True)
        if len(text) > 200:  # likely a review
            parsed_reviews.append(parse_review_text(text, reviewer_id=f"R{i+1}"))

    forum_id = _extract_forum_id(url)
    return ReviewSet(
        paper_title=title,
        submission_id=forum_id,
        reviews=parsed_reviews,
    )
