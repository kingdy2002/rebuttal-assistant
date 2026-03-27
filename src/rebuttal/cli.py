"""CLI entry point for rebuttal assistant."""

import json
import sys
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from .storage.workspace import Workspace
from .storage.versioning import VersionManager
from .parsing.paper_parser import parse_paper
from .parsing.review_parser import parse_review_set_json, parse_review_text
from .fetching.openreview_client import fetch_reviews
from .parsing.rebuttal_doc_parser import parse_rebuttal_docx
from .analysis.concern_extractor import extract_concerns
from .analysis.completeness import check_completeness
from .formatting.openreview_format import format_rebuttal
from .formatting.tone_rules import check_tone
from .formatting.wordcount import count_words, count_all_responses

app = typer.Typer(help="ML Conference Rebuttal Assistant CLI")
console = Console()


def get_workspace() -> Workspace:
    return Workspace(Path("workspace"))


def get_version_manager() -> VersionManager:
    return VersionManager(Path("workspace/versions"))


# ── Paper ──

@app.command()
def parse_paper_cmd(pdf_path: str):
    """Parse a paper PDF into structured sections."""
    ws = get_workspace()
    result = parse_paper(pdf_path)
    ws.save_paper(result)
    console.print(f"[green]Paper parsed:[/green] {result['title']}")
    console.print(f"  Sections: {len(result['sections'])}")
    console.print(f"  Pages: {len(result['pages'])}")
    for s in result["sections"]:
        console.print(f"    - {s['name']} (pp. {s['page_start']}-{s['page_end']})")


# ── Reviews ──

@app.command()
def fetch_reviews_cmd(url: str):
    """Fetch reviews from OpenReview URL."""
    ws = get_workspace()
    review_set = fetch_reviews(url)
    ws.save_review_set(review_set)
    console.print(f"[green]Reviews fetched:[/green] {len(review_set.reviews)} reviews")
    for r in review_set.reviews:
        console.print(f"  {r.reviewer_id}: rating={r.rating}, weaknesses={len(r.weaknesses)}, questions={len(r.questions)}")


@app.command()
def load_reviews(json_path: str):
    """Load reviews from a local JSON file."""
    ws = get_workspace()
    data = json.loads(Path(json_path).read_text(encoding="utf-8"))
    review_set = parse_review_set_json(data)
    ws.save_review_set(review_set)
    console.print(f"[green]Reviews loaded:[/green] {len(review_set.reviews)} reviews")


@app.command()
def load_rebuttal_doc(docx_path: str):
    """Load a rebuttal .docx document containing reviews + rebuttal drafts."""
    ws = get_workspace()
    result = parse_rebuttal_docx(docx_path)

    review_set = result["review_set"]
    drafts = result["drafts"]

    # Save reviews
    ws.save_review_set(review_set)
    console.print(f"[green]Reviews loaded from docx:[/green] {len(review_set.reviews)} reviewers")

    for r in review_set.reviews:
        console.print(f"  {r.reviewer_id}: weaknesses={len(r.weaknesses)}, questions={len(r.questions)}")

    # Extract concerns
    analysis = extract_concerns(review_set)
    ws.save_concern_analysis(analysis)
    console.print(f"[green]Concerns extracted:[/green] {len(analysis.concerns)} total")

    # Save draft responses if present
    if drafts:
        draft_count = 0
        for rid, concern_drafts in drafts.items():
            for cid, text in concern_drafts.items():
                if text.strip():
                    ws.save_response_text(rid, cid, text)
                    draft_count += 1
        console.print(f"[green]Rebuttal drafts loaded:[/green] {draft_count} drafts")
    else:
        console.print("[yellow]No rebuttal drafts found in document.[/yellow]")


# ── Concerns ──

@app.command()
def extract_concerns_cmd():
    """Extract concerns from loaded reviews (structural extraction only)."""
    ws = get_workspace()
    review_set = ws.load_review_set()
    if not review_set:
        console.print("[red]No reviews loaded. Run fetch-reviews or load-reviews first.[/red]")
        raise typer.Exit(1)

    analysis = extract_concerns(review_set)
    ws.save_concern_analysis(analysis)

    console.print(f"[green]Concerns extracted:[/green] {len(analysis.concerns)} total")
    console.print(json.dumps(analysis.summary_statistics, indent=2, ensure_ascii=False))


# ── Context loading ──

@app.command()
def load_context():
    """Print paper summary + concerns as structured text for Claude Code to read."""
    ws = get_workspace()

    paper = ws.load_paper()
    if paper:
        console.print("=" * 60)
        console.print("[bold]PAPER[/bold]")
        console.print(f"Title: {paper.get('title', 'N/A')}")
        for s in paper.get("sections", []):
            console.print(f"\n--- {s['name'].upper()} ---")
            # Print first 500 chars of each section
            text = s["text"][:500]
            console.print(text)
            if len(s["text"]) > 500:
                console.print(f"  ... ({len(s['text'])} chars total)")

    concerns = ws.load_all_concerns()
    if concerns:
        console.print("\n" + "=" * 60)
        console.print("[bold]CONCERNS[/bold]")
        for c in concerns:
            console.print(f"\n[{c.id}] ({c.type}) severity={c.severity.value} category={c.category.value}")
            console.print(f"  {c.original_text[:200]}")
            if c.status.value != "not_started":
                console.print(f"  status: {c.status.value}")

    strategy = ws.load_strategy()
    if strategy:
        console.print("\n" + "=" * 60)
        console.print(f"[bold]STRATEGY (v{strategy.version})[/bold]")
        console.print(f"Approach: {strategy.overall_approach}")
        for t in strategy.themes:
            console.print(f"  [{t.theme_id}] {t.title} (priority={t.priority})")
            console.print(f"    Addresses: {', '.join(t.addresses_concerns)}")

    # Load reference patterns
    patterns = ws.load_pattern_collection()
    if patterns and patterns.merged_guidelines:
        console.print("\n" + "=" * 60)
        console.print("[bold]REFERENCE PATTERNS[/bold]")
        console.print(patterns.merged_guidelines[:1000])


# ── Strategy ──

@app.command()
def save_strategy():
    """Save strategy JSON from stdin."""
    ws = get_workspace()
    vm = get_version_manager()

    data = json.load(sys.stdin)
    from .models.strategy import Strategy
    strategy = Strategy(**data)

    # Version the previous strategy if exists
    strategy_path = Path("workspace/strategy.json")
    if strategy_path.exists():
        old = ws.load_strategy()
        if old:
            vm.save_version("strategy", strategy_path, old.version)

    ws.save_strategy(strategy)
    console.print(f"[green]Strategy saved (v{strategy.version})[/green]")


@app.command()
def save_strategy_eval():
    """Save strategy evaluation JSON from stdin."""
    ws = get_workspace()
    data = json.load(sys.stdin)
    from .models.strategy import StrategyEvaluation
    eval_ = StrategyEvaluation(**data)
    ws.save_strategy_eval(eval_)
    console.print(f"[green]Strategy evaluation saved[/green]")


# ── Responses ──

@app.command()
def save_response(reviewer: str, concern: str):
    """Save a response text from stdin for a specific reviewer/concern."""
    ws = get_workspace()
    text = sys.stdin.read()
    ws.save_response_text(reviewer, concern, text)

    # Update meta
    meta = ws.load_response_meta(reviewer)
    strategy = ws.load_strategy()
    meta["strategy_version"] = strategy.version if strategy else 0
    ws.save_response_meta(reviewer, meta)

    wc = count_words(text)
    console.print(f"[green]Response saved:[/green] {reviewer}/{concern} ({wc['words']} words)")


# ── Completeness ──

@app.command()
def completeness_check():
    """Check if all concerns have been addressed."""
    ws = get_workspace()
    report = check_completeness(ws)

    table = Table(title="Completeness Report")
    table.add_column("Metric", style="bold")
    table.add_column("Value")

    table.add_row("Total Concerns", str(report["total_concerns"]))
    table.add_row("Addressed", f"{report['addressed_count']} ({report['completion_rate']:.0%})")
    table.add_row("In Progress", str(report["in_progress_count"]))
    table.add_row("Not Started", str(report["not_started_count"]))
    table.add_row("Stale Responses", str(report["stale_count"]))

    console.print(table)

    if report["not_started"]:
        console.print(f"\n[yellow]Not started:[/yellow] {', '.join(report['not_started'])}")
    if report["stale_responses"]:
        console.print(f"\n[yellow]Stale (strategy updated):[/yellow]")
        for s in report["stale_responses"]:
            console.print(f"  {s['concern_id']}: response v{s['response_strategy_version']} < strategy v{s['current_strategy_version']}")

    # Also save as JSON
    ws._write_json(Path("workspace/completeness_report.json"), report)


# ── Format ──

@app.command()
def format_output():
    """Format all responses into final OpenReview rebuttal."""
    ws = get_workspace()
    text = format_rebuttal(ws)
    ws.save_final_rebuttal(text)
    console.print(f"[green]Final rebuttal saved to workspace/output/final_rebuttal.md[/green]")
    wc = count_words(text)
    console.print(f"  Total: {wc['words']} words, {wc['characters']} chars")


# ── Tone ──

@app.command()
def tone_check(file_path: str = ""):
    """Check tone of a response file or all responses."""
    ws = get_workspace()

    if file_path:
        text = Path(file_path).read_text(encoding="utf-8")
        result = check_tone(text)
        _print_tone_result(file_path, result)
    else:
        # Check all responses
        concerns = ws.load_all_concerns()
        for c in concerns:
            rid = c.reviewer_id
            cid = c.id.split("-")[-1]
            text = ws.load_response_text(rid, cid)
            if text.strip():
                result = check_tone(text)
                _print_tone_result(f"{rid}/{cid}", result)


def _print_tone_result(label: str, result: dict):
    overall = result["overall"]
    color = {"good": "green", "needs_attention": "yellow", "problematic": "red"}[overall]
    console.print(f"\n[{color}]{label}: {overall}[/{color}]")
    for flag in result["flags"]:
        if flag["type"] != "positive":
            console.print(f"  L{flag['line']}: [{flag['type']}] '{flag['match']}' — {flag['suggestion']}")


# ── Word count ──

@app.command()
def wordcount():
    """Show word counts for all responses."""
    ws = get_workspace()
    results = count_all_responses(ws)

    table = Table(title="Word Counts")
    table.add_column("Reviewer", style="bold")
    table.add_column("Point")
    table.add_column("Words", justify="right")

    for rid, points in sorted(results.items()):
        if rid.startswith("_"):
            continue
        for cid, wc in sorted(points.items()):
            if cid.startswith("_"):
                table.add_row(rid, "TOTAL", f"[bold]{points['_total']}[/bold]")
            else:
                table.add_row(rid, cid, str(wc["words"]))

    table.add_row("", "GRAND TOTAL", f"[bold]{results['_grand_total']}[/bold]")
    console.print(table)


# ── References ──

@app.command()
def import_reference(path: str, description: str = ""):
    """Import a reference rebuttal file (text/PDF)."""
    ws = get_workspace()

    file_path = Path(path)
    if file_path.suffix == ".pdf":
        paper_data = parse_paper(path)
        text = paper_data["full_text"]
    elif file_path.suffix in (".docx", ".doc"):
        from docx import Document as DocxDocument
        doc = DocxDocument(path)
        parts = []
        for para in doc.paragraphs:
            if para.text.strip():
                parts.append(para.text.strip())
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        parts.append(cell.text.strip())
        text = "\n".join(parts)
    else:
        text = file_path.read_text(encoding="utf-8")

    # Generate ID
    existing = ws.load_references()
    ref_id = f"ref_{len(existing) + 1:03d}"

    from .models.reference import ReferenceRebuttal
    ref = ReferenceRebuttal(
        id=ref_id,
        source=str(file_path),
        description=description,
        raw_text=text,
    )
    ws.save_reference(ref)
    console.print(f"[green]Reference imported:[/green] {ref_id} from {path}")
    console.print("Run /reference-import in Claude Code to extract patterns from this reference.")


@app.command()
def list_references():
    """List all imported references."""
    ws = get_workspace()
    refs = ws.load_references()

    if not refs:
        console.print("[yellow]No references imported yet.[/yellow]")
        return

    table = Table(title="Reference Rebuttals")
    table.add_column("ID")
    table.add_column("Source")
    table.add_column("Description")
    table.add_column("Active")
    table.add_column("Patterns")

    for ref in refs:
        has_patterns = "Yes" if ref.patterns else "No"
        table.add_row(ref.id, ref.source, ref.description, str(ref.is_active), has_patterns)

    console.print(table)


# ── Versions ──

@app.command()
def version_list():
    """List all saved versions."""
    vm = get_version_manager()
    for type_name in ["strategy", "response"]:
        versions = vm.list_versions(type_name)
        if versions:
            console.print(f"\n[bold]{type_name} versions:[/bold]")
            for v in versions:
                console.print(f"  v{v['version']}: {v['file']}")


# ── Status ──

@app.command()
def status():
    """Show current workspace status."""
    ws = get_workspace()
    s = ws.get_status()

    table = Table(title="Workspace Status")
    table.add_column("Item", style="bold")
    table.add_column("Value")

    table.add_row("Paper loaded", str(s["paper_loaded"]))
    table.add_row("Reviews loaded", str(s["reviews_loaded"]))
    table.add_row("Total concerns", str(s["total_concerns"]))
    table.add_row("Strategy version", str(s["strategy_version"]))
    table.add_row("Responses written", str(s["responses_written"]))
    table.add_row("References", f"{s['active_references']}/{s['references_count']}")

    if s["concerns_by_status"]:
        table.add_row("", "")
        for status_name, count in s["concerns_by_status"].items():
            table.add_row(f"  {status_name}", str(count))

    console.print(table)


if __name__ == "__main__":
    app()
