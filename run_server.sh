#!/bin/bash
# Run the rebuttal assistant web server
# Usage: bash run_server.sh
# Prereq: conda environment "rebuttal" with dependencies installed

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_NAME="${CONDA_DEFAULT_ENV:-rebuttal}"

# Activate conda if not already active
if [ -z "$CONDA_EXE" ]; then
    echo "Error: conda not found. Please install conda first."
    exit 1
fi
CONDA_SH="$(dirname "$CONDA_EXE")/../etc/profile.d/conda.sh"
source "$CONDA_SH"
conda activate "$ENV_NAME"
cd "$SCRIPT_DIR"

# Auto-start claude-agent tmux session if not running
if ! tmux has-session -t claude-agent 2>/dev/null; then
    echo "Creating claude-agent tmux session..."
    tmux new-session -d -s claude-agent -c "$SCRIPT_DIR"
    tmux send-keys -t claude-agent "source \"$CONDA_SH\" && conda activate $ENV_NAME && claude --dangerously-skip-permissions" Enter
    echo "claude-agent session started. Waiting for Claude Code to initialize..."
    sleep 3
else
    echo "claude-agent tmux session already running."
fi

python -m rebuttal.server
