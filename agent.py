"""
Autonomous Data Analyst Agent
==============================
Give it a CSV and a question. It will explore the data, write and run
its own Python code, create charts, and finish with a written report.

Setup:
    pip install anthropic pandas matplotlib
    export ANTHROPIC_API_KEY="your-key-here"

Usage:
    python agent.py data.csv "What are the main trends in this data?"
"""

import io
import sys
import contextlib
import traceback

from anthropic import Anthropic

client = Anthropic()  # reads ANTHROPIC_API_KEY from your environment

MODEL = "claude-sonnet-4-6"
MAX_STEPS = 15  # safety limit so the loop can't run forever

# ---------------------------------------------------------------------------
# 1. The tool: run Python code and capture whatever it prints (or the error)
# ---------------------------------------------------------------------------

# One shared namespace so variables persist between steps,
# just like cells in a Jupyter notebook.
EXEC_NAMESPACE = {}


def run_python(code: str) -> str:
    """Execute code, return printed output or the error traceback."""
    stdout = io.StringIO()
    try:
        with contextlib.redirect_stdout(stdout):
            exec(code, EXEC_NAMESPACE)
        output = stdout.getvalue()
        return output if output.strip() else "(code ran successfully, no output printed)"
    except Exception:
        # Send the error back to the model so it can fix its own code
        return f"ERROR:\n{traceback.format_exc()}"


# The schema tells Claude what the tool does and what input it takes
TOOLS = [
    {
        "name": "run_python",
        "description": (
            "Execute Python code for data analysis. pandas and matplotlib are "
            "installed. Variables persist between calls (like notebook cells). "
            "Use print() to see results. Save charts with plt.savefig() — do "
            "NOT use plt.show(). Load the CSV yourself in your first call."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "code": {"type": "string", "description": "Python code to execute"}
            },
            "required": ["code"],
        },
    }
]

SYSTEM_PROMPT = """You are an autonomous data analyst. You have a run_python tool.

Work step by step:
1. Load the CSV and profile it (shape, columns, dtypes, missing values, df.head()).
2. Decide what cleaning is needed and do it.
3. Explore: statistics, groupings, correlations — whatever answers the user's question.
4. Create 2-3 charts with matplotlib, saved as PNG files (plt.savefig, then plt.close()).
5. When you have enough insight, STOP calling tools and write a final report in
   markdown: key findings, supporting numbers, and which chart files you saved.

Keep each code block small and focused. If code errors, read the traceback and fix it.
"""

# ---------------------------------------------------------------------------
# 2. The agent loop
# ---------------------------------------------------------------------------


def run_agent(csv_path: str, question: str) -> str:
    messages = [
        {
            "role": "user",
            "content": f"The CSV file is at: {csv_path}\n\nMy question: {question}",
        }
    ]

    for step in range(1, MAX_STEPS + 1):
        response = client.messages.create(
            model=MODEL,
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )

        # Add Claude's turn (thoughts + any tool calls) to the history
        messages.append({"role": "assistant", "content": response.content})

        # If Claude didn't call a tool, it's done — the text is the report
        if response.stop_reason != "tool_use":
            report = "".join(b.text for b in response.content if b.type == "text")
            return report

        # Otherwise, execute each tool call and send the results back
        tool_results = []
        for block in response.content:
            if block.type == "text" and block.text.strip():
                print(f"\n[step {step}] Claude: {block.text.strip()[:200]}")
            if block.type == "tool_use":
                print(f"[step {step}] running code...")
                print("-" * 40)
                print(block.input["code"])
                print("-" * 40)
                result = run_python(block.input["code"])
                print(f"output: {result[:300]}")
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result[:5000],  # truncate huge outputs
                    }
                )

        messages.append({"role": "user", "content": tool_results})

    return "Reached max steps without finishing. Try a more specific question."


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print('Usage: python agent.py <file.csv> "<your question>"')
        sys.exit(1)

    final_report = run_agent(sys.argv[1], sys.argv[2])
    print("\n" + "=" * 60)
    print("FINAL REPORT")
    print("=" * 60)
    print(final_report)

    with open("report.md", "w") as f:
        f.write(final_report)
    print("\nSaved to report.md")
