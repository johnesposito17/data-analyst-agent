# Autonomous Data Analyst Agent

An AI agent that analyzes any CSV file end-to-end with no human guidance. Give it a dataset and a question — it profiles the data, writes and executes its own Python code, self-corrects when code fails, generates charts, and delivers a written report.

## How it works

The agent is a loop between an LLM (Claude) and a Python execution tool:

1. Claude receives the CSV path and your question
2. It decides what code to run next (profiling, cleaning, analysis, charting)
3. The code executes locally; printed output — or the error traceback — is sent back
4. Claude reads the result and decides the next step, fixing its own bugs when code errors
5. When it has enough insight, it stops calling tools and writes a markdown report

The LLM never sees the raw dataset — only the outputs of the code it writes. This keeps token costs low and works on datasets of any size.

## Setup

```bash
pip install anthropic pandas matplotlib
export ANTHROPIC_API_KEY="your-key"   # get one at console.anthropic.com
```

## Usage

```bash
python agent.py sales.csv "What drives revenue and are there seasonal patterns?"
```

Output: a `report.md` file plus PNG charts saved to the working directory. Try it first on a Kaggle dataset like the Titanic or a retail sales CSV.

## Roadmap / stretch goals

- [ ] Streamlit web UI (upload CSV, watch the agent work live)
- [ ] SQL support — point it at a SQLite database instead of a CSV
- [ ] Sandboxed code execution (subprocess or Docker) instead of exec()
- [ ] Cost tracking per analysis run
- [ ] Evaluation set: 10 datasets with known findings, measure hit rate

## Security note

This starter uses `exec()`, which runs model-generated code with full access to your machine. Fine for a personal project on your own data; for anything shared or public, run the code in a subprocess with a timeout, or a Docker container.
