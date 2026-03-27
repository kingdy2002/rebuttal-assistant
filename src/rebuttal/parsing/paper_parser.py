"""Parse a paper PDF into structured sections."""

import re
from pathlib import Path

import pdfplumber


SECTION_PATTERNS = [
    r"^(\d+\.?\s+)(introduction|related work|background|method|approach|"
    r"experiment|result|discussion|conclusion|appendix|abstract|"
    r"preliminary|preliminaries|setup|evaluation|analysis|limitation|"
    r"broader impact|acknowledgment)",
    r"^(abstract)\s*$",
]

COMPILED_PATTERNS = [re.compile(p, re.IGNORECASE) for p in SECTION_PATTERNS]


def parse_paper(pdf_path: str | Path) -> dict:
    """Extract text from PDF and split into sections.

    Returns:
        {
            "title": str,
            "full_text": str,
            "sections": [{"name": str, "text": str, "page_start": int, "page_end": int}],
            "pages": [{"page_num": int, "text": str}],
        }
    """
    pdf_path = Path(pdf_path)
    pages = []
    full_text_parts = []

    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            text = page.extract_text() or ""
            pages.append({"page_num": i + 1, "text": text})
            full_text_parts.append(text)

    full_text = "\n".join(full_text_parts)

    # Try to extract title from first page (first non-empty line)
    title = ""
    for line in pages[0]["text"].split("\n") if pages else []:
        line = line.strip()
        if len(line) > 10:
            title = line
            break

    sections = _extract_sections(full_text, pages)

    return {
        "title": title,
        "full_text": full_text,
        "sections": sections,
        "pages": pages,
        "source_file": str(pdf_path),
    }


def _extract_sections(full_text: str, pages: list[dict]) -> list[dict]:
    """Split full text into sections based on heading patterns."""
    lines = full_text.split("\n")
    section_starts = []

    for i, line in enumerate(lines):
        stripped = line.strip()
        for pattern in COMPILED_PATTERNS:
            if pattern.match(stripped):
                section_starts.append((i, stripped))
                break

    if not section_starts:
        return [{"name": "full", "text": full_text, "page_start": 1, "page_end": len(pages)}]

    sections = []
    for idx, (start_line, name) in enumerate(section_starts):
        end_line = section_starts[idx + 1][0] if idx + 1 < len(section_starts) else len(lines)
        text = "\n".join(lines[start_line:end_line]).strip()
        sections.append({
            "name": _normalize_section_name(name),
            "text": text,
            "page_start": _find_page(start_line, lines, pages),
            "page_end": _find_page(end_line - 1, lines, pages),
        })

    return sections


def _normalize_section_name(heading: str) -> str:
    """Remove numbering from section name."""
    heading = re.sub(r"^\d+\.?\s*", "", heading).strip()
    return heading.lower()


def _find_page(line_idx: int, lines: list[str], pages: list[dict]) -> int:
    """Approximate which page a line belongs to."""
    char_pos = sum(len(l) + 1 for l in lines[:line_idx])
    running = 0
    for p in pages:
        running += len(p["text"]) + 1
        if running >= char_pos:
            return p["page_num"]
    return pages[-1]["page_num"] if pages else 1
