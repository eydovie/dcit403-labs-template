import re
import sys
import time
from pathlib import Path

import workflow

HERE = Path(__file__).parent
RUNS = HERE / "evidence" / "runs"
RUNS.mkdir(parents=True, exist_ok=True)


def load_cases():
    text = (HERE / "tests" / "complaints.md").read_text(encoding="utf-8")
    return [m.group(1).strip() for m in re.finditer(r"^\s*\d+\.\s+(.*)$", text, re.M)]


def run_case(n, mode):
    cases = load_cases()
    workflow.USE_SKILL = (mode == "skill")
    out = workflow.run(cases[n - 1])
    body = (f"# Case {n} ({mode})\n\nComplaint: {cases[n-1]}\n\n"
            f"Category: {out.get('category')}\nSentiment: {out.get('sentiment')}\n"
            f"Team: {out.get('team')}\nVerdict: {out.get('verdict')}\n"
            f"Revisions: {out.get('revisions')}\n\nReply:\n{out.get('reply')}\n")
    (RUNS / f"case{n}_{mode}.md").write_text(body, encoding="utf-8")
    print(body)


if __name__ == "__main__":
    which, mode = sys.argv[1], sys.argv[2]          # e.g.  3 skill   |   all baseline
    total = len(load_cases())
    numbers = range(1, total + 1) if which == "all" else [int(which)]
    for i, n in enumerate(numbers):
        if i:
            print("(waiting 60 s for the token limit...)")
            time.sleep(60)
        run_case(n, mode)