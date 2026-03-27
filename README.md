# Rebuttal Assistant

ML conference rebuttal writing assistant powered by Claude Code. Designed for OpenReview-based conferences (NeurIPS, ICLR, ICML).

Provides a structured workflow for analyzing reviews, building rebuttal strategies, drafting responses, and formatting final submissions — all through a web UI + Claude Code integration.

## Features

- **Review Analysis**: Fetch reviews from OpenReview, extract and categorize concerns by type/severity
- **Strategy Planning**: Build per-reviewer, per-concern rebuttal strategies with evaluation feedback
- **Response Drafting**: Draft, evaluate, improve, and debate responses with AI-powered review simulation
- **Web Dashboard**: Real-time web UI for managing the entire rebuttal workflow
- **Claude Code Integration**: Commands dispatched to Claude Code via tmux for LLM-powered tasks

## Prerequisites

- Python 3.11+
- [conda](https://docs.conda.io/en/latest/miniconda.html) (Miniconda or Anaconda)
- [Claude Code](https://docs.anthropic.com/en/docs/claude-code) CLI installed (`npm install -g @anthropic-ai/claude-code`)
- [tmux](https://github.com/tmux/tmux)

## Installation

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/rebuttal-assistant.git
cd rebuttal-assistant

# Create and activate conda environment
conda create -n rebuttal python=3.11 -y
conda activate rebuttal

# Install the package
pip install -e .
```

## Quick Start

### 1. Start the server

```bash
bash run_server.sh
```

This will:
- Activate the conda environment
- Auto-create a `claude-agent` tmux session with Claude Code running
- Start the web server at `http://localhost:8000`

### 2. Open the web UI

Navigate to `http://localhost:8000` in your browser.

### 3. Follow the workflow

1. **Setup**: Upload your paper PDF and fetch reviews from OpenReview
2. **Analysis**: Run `/review-analyze` to extract and categorize concerns
3. **Strategy**: Draft, evaluate, and improve your rebuttal strategy
4. **Responses**: Draft responses per reviewer/concern, evaluate and refine
5. **Review**: Check completeness, tone, and format for OpenReview submission

## Workflow Commands

| Stage | Command | Description |
|-------|---------|-------------|
| Setup | `/paper-parse <pdf>` | Parse paper PDF into structured sections |
| Setup | `/review-fetch <url>` | Fetch reviews from OpenReview URL |
| Setup | `/load-rebuttal-doc <docx>` | Load existing rebuttal draft from .docx |
| Analysis | `/review-analyze` | Extract and classify concerns |
| Strategy | `/strategy-draft` | Build rebuttal strategy |
| Strategy | `/strategy-evaluate` | Evaluate strategy coverage and persuasiveness |
| Strategy | `/strategy-improve` | Improve strategy based on evaluation |
| Response | `/response-draft <R_id> <W/Q_id>` | Draft response for specific concern |
| Response | `/response-evaluate <R_id> <W/Q_id>` | Evaluate response quality |
| Response | `/response-improve <R_id> <W/Q_id>` | Improve response |
| Response | `/debate <R_id> <W/Q_id>` | Simulate reviewer debate |
| Review | `/completeness-check` | Verify all concerns are addressed |
| Review | `/tone-check` | Check for defensive/aggressive tone |
| Review | `/response-format` | Format for OpenReview submission |

## Project Structure

```
rebuttal-assistant/
├── src/rebuttal/
│   ├── web/              # FastAPI web server + templates
│   ├── models/           # Pydantic data models
│   ├── storage/          # Workspace management
│   ├── analysis/         # Concern extraction, completeness check
│   ├── parsing/          # Paper/review/docx parsers
│   ├── formatting/       # Tone check, word count, output formatting
│   ├── fetching/         # OpenReview API client
│   ├── cli.py            # CLI commands (Typer)
│   └── server.py         # Server entry point
├── .claude/commands/     # Claude Code slash command definitions
├── workspace/            # Working data (gitignored)
├── run_server.sh         # Server startup script
└── CLAUDE.md             # Claude Code project instructions
```

## Workspace Structure

The `workspace/` directory (created at runtime, gitignored) stores all working data:

```
workspace/
├── paper.json            # Parsed paper
├── reviews.json          # Fetched reviews
├── concerns/{R_id}/      # Extracted concerns per reviewer
├── strategy.json         # Rebuttal strategy
├── strategy_eval.json    # Strategy evaluation
├── responses/{R_id}/     # Response drafts per reviewer
├── evaluations/{R_id}/   # Response evaluations
├── debates/              # Debate records
├── references/           # Reference rebuttal patterns
└── output/               # Formatted output
```

## Configuration

- **Port**: Default `8000`, change in `src/rebuttal/server.py`
- **Conda env name**: Default `rebuttal`, set `CONDA_DEFAULT_ENV` env var to override

## License

MIT
