"""FastAPI web server for rebuttal assistant visualization and command dispatch."""

import json
import os
import subprocess
import uuid
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, UploadFile, File, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from ..storage.workspace import Workspace
from ..formatting.wordcount import count_words, count_all_responses
from ..formatting.tone_rules import check_tone
from ..analysis.completeness import check_completeness
from ..parsing.rebuttal_doc_parser import parse_rebuttal_docx
from ..analysis.concern_extractor import extract_concerns

app = FastAPI(title="Rebuttal Assistant")

WEB_DIR = Path(__file__).parent
TEMPLATES_DIR = WEB_DIR / "templates"
STATIC_DIR = WEB_DIR / "static"

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


# Jinja2 helper: safely get field from model or dict
def _jinja_getfield(obj, field, default=""):
    if obj is None:
        return default
    if isinstance(obj, dict):
        val = obj.get(field, default)
    else:
        val = getattr(obj, field, default)
    # Unwrap enums
    if hasattr(val, "value"):
        return val.value
    return val


templates.env.globals["f"] = _jinja_getfield

WORKSPACE_PATH = Path("workspace")
COMMANDS_QUEUE = WORKSPACE_PATH / "commands"


def get_workspace() -> Workspace:
    return Workspace(WORKSPACE_PATH)


def render(request: Request, name: str, context: dict) -> HTMLResponse:
    """Render a template with request in context."""
    context["request"] = request
    return templates.TemplateResponse(request=request, name=name, context=context)


# ── Pages ──

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    ws = get_workspace()
    status = ws.get_status()
    return render(request, "dashboard.html", {
        "status": status,
        "page": "dashboard",
    })


@app.get("/setup", response_class=HTMLResponse)
async def setup_page(request: Request):
    ws = get_workspace()
    refs = ws.load_references()
    return render(request, "setup.html", {
        "refs": refs,
        "page": "setup",
    })


@app.get("/analysis", response_class=HTMLResponse)
async def analysis_page(request: Request):
    ws = get_workspace()
    concerns = ws.load_all_concerns()
    reviews = ws.load_review_set()

    by_reviewer: dict[str, list] = {}
    for c in concerns:
        rid = _jinja_getfield(c, "reviewer_id", "unknown")
        by_reviewer.setdefault(rid, []).append(c)

    return render(request, "analysis.html", {
        "concerns_by_reviewer": by_reviewer,
        "reviews": reviews,
        "page": "analysis",
    })


@app.get("/strategy", response_class=HTMLResponse)
async def strategy_page(request: Request):
    ws = get_workspace()
    strategy = ws.load_strategy()
    strategy_eval = ws.load_strategy_eval()

    # Build per-reviewer strategy view from concern_to_theme_map + themes
    per_reviewer: dict[str, list] = {}
    if strategy:
        s = strategy if isinstance(strategy, dict) else strategy.model_dump()
        theme_map = s.get("concern_to_theme_map", {})
        themes = s.get("themes", [])
        per_concern_notes = s.get("per_concern_notes", {})

        # Index themes by id
        theme_by_id = {}
        for t in themes:
            tid = t.get("theme_id") or t.get("id", "")
            theme_by_id[tid] = t

        # Index concerns by id for original_text lookup
        all_concerns = ws.load_all_concerns()
        concern_by_id = {}
        for c in all_concerns:
            cid_full = c.get("id", "") if isinstance(c, dict) else getattr(c, "id", "")
            if cid_full:
                orig = c.get("original_text", "") if isinstance(c, dict) else getattr(c, "original_text", "")
                concern_by_id[cid_full] = orig

        for concern_id, theme_ids in sorted(theme_map.items()):
            rid = concern_id.split("-")[0]
            cid = concern_id.split("-", 1)[1] if "-" in concern_id else concern_id

            # Normalize to list
            if isinstance(theme_ids, str):
                theme_ids = [theme_ids]

            matched_themes = [theme_by_id[tid] for tid in theme_ids if tid in theme_by_id]

            per_reviewer.setdefault(rid, []).append({
                "concern_id": concern_id,
                "cid": cid,
                "theme_ids": theme_ids,
                "themes": matched_themes,
                "note": per_concern_notes.get(concern_id, ""),
                "original_text": concern_by_id.get(concern_id, ""),
                "eval_items": [],  # filled below
            })

        # Map strategy_eval data to per-concern items
        if strategy_eval:
            se = strategy_eval if isinstance(strategy_eval, dict) else strategy_eval.model_dump() if hasattr(strategy_eval, 'model_dump') else {}

            # Collect eval suggestions that reference specific concerns
            eval_suggestions = se.get("suggestions", [])
            eval_focus = se.get("focus", "")
            eval_gaps = se.get("gaps", [])

            # Build a flat lookup: concern_id -> list of eval items
            concern_eval_items: dict[str, list] = {}

            for sug in eval_suggestions:
                sug_text = sug.get("suggestion", sug) if isinstance(sug, dict) else str(sug)
                sug_priority = sug.get("priority", "") if isinstance(sug, dict) else ""
                sug_rationale = sug.get("rationale", "") if isinstance(sug, dict) else ""
                # Match concern IDs mentioned in the suggestion text
                for cid_full in theme_map.keys():
                    if cid_full in sug_text:
                        concern_eval_items.setdefault(cid_full, []).append({
                            "type": "suggestion",
                            "priority": sug_priority,
                            "text": sug_text,
                            "rationale": sug_rationale,
                        })

            for gap in eval_gaps:
                gap_text = gap if isinstance(gap, str) else str(gap)
                for cid_full in theme_map.keys():
                    if cid_full in gap_text:
                        concern_eval_items.setdefault(cid_full, []).append({
                            "type": "gap",
                            "text": gap_text,
                        })

            # Key points evaluation (e.g. t1_key_points_evaluation)
            for key in se:
                if key.endswith("_key_points_evaluation"):
                    for kp_eval in se[key]:
                        kp_text = kp_eval.get("key_point", "")
                        kp_analysis = kp_eval.get("analysis", kp_eval.get("analysis_positive", ""))
                        kp_score = kp_eval.get("reviewer_perspective_score", 0)
                        kp_risk = kp_eval.get("risk", "")
                        kp_recommendation = kp_eval.get("recommendation", "")
                        # Match to focus concern
                        focus_concern = eval_focus.split(" ")[0] if eval_focus else ""
                        if focus_concern:
                            concern_eval_items.setdefault(focus_concern, []).append({
                                "type": "kp_eval",
                                "key_point": kp_text,
                                "score": kp_score,
                                "analysis": kp_analysis,
                                "risk": kp_risk,
                                "recommendation": kp_recommendation,
                            })

            # Attach eval items to per_reviewer entries
            for rid_items in per_reviewer.values():
                for item in rid_items:
                    item["eval_items"] = concern_eval_items.get(item["concern_id"], [])

    return render(request, "strategy.html", {
        "strategy": strategy,
        "strategy_eval": strategy_eval,
        "per_reviewer": per_reviewer,
        "page": "strategy",
    })


@app.get("/responses", response_class=HTMLResponse)
async def responses_page(request: Request, reviewer: str = "", concern: str = ""):
    ws = get_workspace()
    concerns = ws.load_all_concerns()

    by_reviewer: dict[str, list] = {}
    for c in concerns:
        rid = _jinja_getfield(c, "reviewer_id", "unknown")
        by_reviewer.setdefault(rid, []).append(c)

    current_response = ""
    current_concern = None
    current_eval = None
    current_debate = None

    if reviewer and concern:
        current_response = ws.load_response_text(reviewer, concern)
        current_concern = ws.load_concern(reviewer, concern)
        current_eval = ws.load_response_eval(reviewer, concern)
        current_debate = ws.load_debate(reviewer, concern)

    return render(request, "responses.html", {
        "concerns_by_reviewer": by_reviewer,
        "current_reviewer": reviewer,
        "current_concern_id": concern,
        "current_response": current_response,
        "current_concern": current_concern,
        "current_eval": current_eval,
        "current_debate": current_debate,
        "page": "responses",
    })


@app.get("/references", response_class=HTMLResponse)
async def references_page(request: Request):
    ws = get_workspace()
    refs = ws.load_references()
    patterns = ws.load_pattern_collection()
    return render(request, "references.html", {
        "refs": refs,
        "patterns": patterns,
        "page": "references",
    })


@app.get("/review", response_class=HTMLResponse)
async def review_page(request: Request):
    ws = get_workspace()
    final = ws.load_final_rebuttal()
    completeness = check_completeness(ws) if ws.load_all_concerns() else None
    wc = count_all_responses(ws) if ws.load_all_concerns() else None
    return render(request, "review.html", {
        "final_rebuttal": final,
        "completeness": completeness,
        "wordcount": wc,
        "page": "review",
    })


# ── API Endpoints ──

# CLI commands that can be executed directly (no LLM needed)
CLI_COMMANDS = {
    "paper-parse": lambda args: f"python -m rebuttal.cli parse-paper-cmd {args}",
    "load-rebuttal-doc": lambda args: f"python -m rebuttal.cli load-rebuttal-doc {args}",
    "review-fetch": lambda args: f"python -m rebuttal.cli fetch-reviews-cmd {args}",
    "completeness-check": lambda args: "python -m rebuttal.cli completeness-check",
    "response-format": lambda args: "python -m rebuttal.cli format-output",
    "tone-check": lambda args: f"python -m rebuttal.cli tone-check {args}".strip(),
    "wordcount": lambda args: "python -m rebuttal.cli wordcount",
    "status": lambda args: "python -m rebuttal.cli status",
}

# Commands that need Claude Code (LLM reasoning)
LLM_COMMANDS = {
    "review-analyze", "strategy-draft", "strategy-evaluate", "strategy-improve",
    "experiment-plan", "response-draft", "response-evaluate", "response-improve",
    "response-draft-all", "debate", "reference-import", "full-pipeline",
}

def _conda_prefix() -> str:
    """Build conda activation prefix from CONDA_EXE or fallback."""
    import shutil
    conda_exe = os.environ.get("CONDA_EXE", shutil.which("conda") or "conda")
    conda_sh = Path(conda_exe).parent.parent / "etc" / "profile.d" / "conda.sh"
    env_name = os.environ.get("CONDA_DEFAULT_ENV", "rebuttal")
    return f"source {conda_sh} && conda activate {env_name} && "

CONDA_PREFIX = _conda_prefix()


@app.post("/api/command")
async def send_command(command: str = Form(...), args: str = Form(""), instructions: str = Form("")):
    """Execute a command directly or queue it for Claude Code."""
    full_args = f"{args} {instructions}".strip() if instructions else args

    cmd_id = str(uuid.uuid4())[:8]

    # CLI commands: execute directly
    if command in CLI_COMMANDS:
        shell_cmd = CONDA_PREFIX + CLI_COMMANDS[command](f'"{full_args}"' if full_args else "")
        try:
            result = subprocess.run(
                shell_cmd, shell=True, capture_output=True, text=True,
                timeout=120, cwd=str(Path.cwd()),
                executable="/bin/bash",
            )
            output = result.stdout + result.stderr
            return JSONResponse({
                "status": "completed",
                "command": command,
                "args": full_args,
                "output": output[-2000:],  # last 2000 chars
                "exit_code": result.returncode,
            })
        except subprocess.TimeoutExpired:
            return JSONResponse({"status": "error", "detail": "Command timed out"}, status_code=500)
        except Exception as e:
            return JSONResponse({"status": "error", "detail": str(e)}, status_code=500)

    # LLM commands: send to Claude Code running in tmux session "claude-agent"
    if command in LLM_COMMANDS:
        TMUX_SESSION = "claude-agent"

        # Check if tmux session exists
        check = subprocess.run(
            ["tmux", "has-session", "-t", TMUX_SESSION],
            capture_output=True,
        )
        if check.returncode != 0:
            return JSONResponse({
                "status": "error",
                "detail": (
                    f"tmux 세션 '{TMUX_SESSION}'이 없습니다. "
                    f"터미널에서 다음을 실행하세요:\n"
                    f"  tmux new-session -d -s {TMUX_SESSION} -c {Path.cwd()}\n"
                    f"  tmux send-keys -t {TMUX_SESSION} 'claude' Enter"
                ),
            }, status_code=400)

        # Build the slash command to send (custom commands use /command-name directly)
        slash_cmd = f"/{command} {full_args}".strip()

        # Start capturing tmux output to log file
        COMMANDS_QUEUE.mkdir(parents=True, exist_ok=True)
        log_file = str(COMMANDS_QUEUE / f"{cmd_id}.log")
        subprocess.run(
            ["tmux", "pipe-pane", "-t", TMUX_SESSION, "-o", f"cat >> {log_file}"],
            capture_output=True,
        )

        # Send to tmux session via send-keys
        subprocess.run(
            ["tmux", "send-keys", "-t", TMUX_SESSION, slash_cmd, "Enter"],
            capture_output=True,
        )

        # Save to queue for tracking
        COMMANDS_QUEUE.mkdir(parents=True, exist_ok=True)
        cmd_entry = {
            "id": cmd_id,
            "command": command,
            "args": full_args,
            "status": "sent_to_claude",
            "tmux_session": TMUX_SESSION,
        }
        queue_file = COMMANDS_QUEUE / "pending.json"
        if queue_file.exists():
            queue = json.loads(queue_file.read_text())
        else:
            queue = {"commands": []}
        queue["commands"].append(cmd_entry)
        queue_file.write_text(json.dumps(queue, indent=2, ensure_ascii=False))

        return JSONResponse({
            "status": "sent",
            "command": command,
            "args": full_args,
            "id": cmd_id,
            "message": f"Claude Code에 전송됨: {slash_cmd}",
            "tmux_session": TMUX_SESSION,
        })

    return JSONResponse({"status": "error", "detail": f"Unknown command: {command}"}, status_code=400)


def _save_upload_meta(key: str, value: str):
    """Save upload metadata for auto-fill hints."""
    meta_path = WORKSPACE_PATH / "meta.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    meta[key] = value
    meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False))


def _load_upload_meta() -> dict:
    meta_path = WORKSPACE_PATH / "meta.json"
    return json.loads(meta_path.read_text()) if meta_path.exists() else {}


@app.post("/api/upload/paper")
async def upload_paper(file: UploadFile = File(...)):
    """Upload a paper PDF."""
    upload_dir = WORKSPACE_PATH / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    dest = upload_dir / file.filename
    content = await file.read()
    dest.write_bytes(content)
    _save_upload_meta("last_uploaded_paper", str(dest))
    return JSONResponse({"status": "uploaded", "path": str(dest)})


@app.post("/api/upload/rebuttal-doc")
async def upload_rebuttal_doc(file: UploadFile = File(...)):
    """Upload and parse a rebuttal .docx document."""
    upload_dir = WORKSPACE_PATH / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    dest = upload_dir / file.filename
    content = await file.read()
    dest.write_bytes(content)

    _save_upload_meta("last_uploaded_doc", str(dest))

    try:
        ws = get_workspace()
        result = parse_rebuttal_docx(str(dest))

        review_set = result["review_set"]
        drafts = result["drafts"]

        # Save reviews
        ws.save_review_set(review_set)

        # Extract and save concerns
        analysis = extract_concerns(review_set)
        ws.save_concern_analysis(analysis)

        # Save draft responses
        draft_count = 0
        if drafts:
            for rid, concern_drafts in drafts.items():
                for cid, text in concern_drafts.items():
                    if text.strip():
                        ws.save_response_text(rid, cid, text)
                        draft_count += 1

        return JSONResponse({
            "status": "parsed",
            "path": str(dest),
            "reviewers": len(review_set.reviews),
            "concerns": len(analysis.concerns),
            "drafts": draft_count,
        })
    except Exception as e:
        return JSONResponse({"status": "error", "detail": str(e)}, status_code=400)


@app.post("/api/upload/reference")
async def upload_reference(file: UploadFile = File(...), description: str = Form("")):
    """Upload a reference rebuttal file."""
    upload_dir = WORKSPACE_PATH / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    dest = upload_dir / file.filename
    content = await file.read()
    dest.write_bytes(content)
    return JSONResponse({"status": "uploaded", "path": str(dest), "description": description})


@app.post("/api/edit/response")
async def edit_response(reviewer: str = Form(...), concern: str = Form(...), text: str = Form(...)):
    """Edit a response directly from the web UI."""
    ws = get_workspace()
    ws.save_response_text(reviewer, concern, text)
    return JSONResponse({"status": "saved", "words": count_words(text)["words"]})


@app.post("/api/edit/strategy")
async def edit_strategy(field: str = Form(...), value: str = Form(...),
                        theme_index: int = Form(-1), point_index: int = Form(-1),
                        concern_id: str = Form("")):
    """Edit a strategy field directly from the web UI."""
    ws = get_workspace()
    strategy_path = ws.root / "strategy.json"
    if not strategy_path.exists():
        return JSONResponse({"status": "error", "detail": "No strategy file found"}, status_code=400)

    data = json.loads(strategy_path.read_text())

    if concern_id and field == "per_concern_note":
        # Save per-concern note
        notes = data.setdefault("per_concern_notes", {})
        notes[concern_id] = value
    elif theme_index >= 0:
        if theme_index >= len(data.get("themes", [])):
            return JSONResponse({"status": "error", "detail": "Invalid theme index"}, status_code=400)
        if point_index >= 0:
            data["themes"][theme_index]["key_points"][point_index] = value
        else:
            data["themes"][theme_index][field] = value
    else:
        data[field] = value

    strategy_path.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    return JSONResponse({"status": "saved"})


@app.post("/api/edit/concern")
async def edit_concern(reviewer: str = Form(...), concern_id: str = Form(...), data: str = Form(...)):
    """Edit a concern from the web UI."""
    ws = get_workspace()
    from ..models.concern import Concern
    concern_data = json.loads(data)
    concern = Concern(**concern_data)
    ws.save_concern(concern)
    return JSONResponse({"status": "saved"})


@app.get("/api/status")
async def api_status():
    """Get workspace status as JSON."""
    ws = get_workspace()
    status = ws.get_status()
    status.update(_load_upload_meta())
    return JSONResponse(status)


@app.get("/api/commands/pending")
async def get_pending_commands():
    """Get pending commands."""
    queue_file = COMMANDS_QUEUE / "pending.json"
    if queue_file.exists():
        return JSONResponse(json.loads(queue_file.read_text()))
    return JSONResponse({"commands": []})


@app.get("/api/commands/{cmd_id}/log")
async def get_command_log(cmd_id: str):
    """Get the log output of a running/completed command."""
    log_file = COMMANDS_QUEUE / f"{cmd_id}.log"
    if log_file.exists():
        text = log_file.read_text(encoding="utf-8", errors="replace")
        # Check if process is still running
        is_running = False
        try:
            result = subprocess.run(
                f"pgrep -f '{cmd_id}' 2>/dev/null",
                shell=True, capture_output=True, text=True,
            )
            is_running = result.returncode == 0
        except Exception:
            pass
        return JSONResponse({
            "log": text[-3000:],
            "is_running": is_running,
            "full_length": len(text),
        })
    return JSONResponse({"log": "", "is_running": False})
