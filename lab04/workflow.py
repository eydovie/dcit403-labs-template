import os
import random
import re
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import TypedDict

from dotenv import load_dotenv
import litellm
from litellm import completion
from langgraph.graph import StateGraph, START, END

litellm.suppress_debug_info = True
load_dotenv()

MODEL = os.getenv("LLM_MODEL")
HERE = Path(__file__).parent
EVIDENCE = HERE / "evidence"
EVIDENCE.mkdir(exist_ok=True)
ERROR_LOG = EVIDENCE / "api_errors.log"          # errors go here, not on screen
SKILL_DIR = HERE / "skills" / "complaint-reply"

USE_SKILL = True        # False = baseline (no skill) for before/after testing
WEAKEN_DRAFT = False    # True = deliberately bad draft, to force a check FAIL


class State(TypedDict, total=False):
    complaint: str
    category: str
    sentiment: str
    team: str
    next_steps: str
    ticket: str
    reply: str
    verdict: str
    revisions: int


# ---------- model helper (quiet, retries, handles rate limits) ----------

def log_error(msg):
    with open(ERROR_LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n---\n")


def llm(system: str, user: str, max_tokens: int = 800, tries: int = 4) -> str:
    for _ in range(tries):
        try:
            r = completion(model=MODEL, temperature=0, max_tokens=max_tokens,
                           messages=[{"role": "system", "content": system},
                                     {"role": "user", "content": user}])
            text = (r.choices[0].message.content or "").strip()
            if text:
                return text
            max_tokens *= 2        # reasoning used up the budget; allow more
        except Exception as e:
            s = str(e)
            log_error(s[:1500])
            time.sleep(20 if ("rate_limit" in s or "RateLimit" in s) else 2)
    return ""


# ---------- STEP 1: first nodes ----------

CATEGORIES = ["billing", "network", "account", "other"]
SENTIMENTS = ["positive", "neutral", "negative", "angry"]


def classify(state: State):
    system = """Classify a customer complaint for an internet provider.
Reply with exactly one word: billing, network, account or other.
- billing: charges, payments, refunds, invoices
- network: slow or no internet, outages, router or signal problems
- account: login, password, plan changes, personal details, contract
- other: anything else, including praise, general feedback or enquiries"""
    out = llm(system, state["complaint"], 300).lower()
    words = re.findall(r"[a-z]+", out)
    return {"category": next((w for w in words if w in CATEGORIES), "other")}


def analyse_sentiment(state: State):
    system = """Rate the customer's sentiment.
Reply with exactly one word: positive, neutral, negative or angry.
- angry: insults, shouting, threats
- negative: unhappy but calm
- neutral: factual, no strong feeling
- positive: thanks or praise"""
    out = llm(system, state["complaint"], 300).lower()
    words = re.findall(r"[a-z]+", out)
    return {"sentiment": next((w for w in words if w in SENTIMENTS), "neutral")}


# ---------- STEP 2: team nodes (no model call, so they cost no tokens) ----------

def make_team(team, steps):
    def node(state: State):
        return {"team": team, "next_steps": steps}
    return node


billing = make_team("Billing Team",
                    "Review the charges and correct any verified error within 5 working days.")
network = make_team("Network Team",
                    "Run a line check and respond within 48 hours.")
account = make_team("Account Team",
                    "Verify the customer's identity and update the account within 2 working days.")
other = make_team("Customer Care",
                  "Acknowledge the message and pass it to the right person within 2 working days.")


# ---------- STEP 3: draft, check, revise ----------

def load_skill() -> str:
    parts = []
    for rel in ["SKILL.md", "references/policy.md", "examples/good_reply.md"]:
        parts.append(f"=== {rel} ===\n" + (SKILL_DIR / rel).read_text(encoding="utf-8"))
    return "\n\n".join(parts)


def _brief(state: State, ticket: str) -> str:
    return (f"Complaint: {state['complaint']}\n"
            f"Category: {state.get('category')}\nSentiment: {state.get('sentiment')}\n"
            f"Team: {state.get('team')}\nNext steps: {state.get('next_steps')}\n"
            f"Ticket number: {ticket}")


def draft(state: State):
    ticket = state.get("ticket") or f"NL-{datetime.now().year}-{random.randint(1000, 9999)}"
    if WEAKEN_DRAFT:
        system = ("Reply to the customer in one short sentence. Do not apologise. "
                  "Do not mention ticket numbers or next steps.")
    elif USE_SKILL:
        system = ("You write replies for NetLink Ghana support. "
                  "Follow the skill below exactly.\n\n" + load_skill())
    else:
        system = "You are a NetLink Ghana customer support agent. Write a reply to the complaint."
    return {"ticket": ticket, "reply": llm(system, _brief(state, ticket), 900),
            "revisions": state.get("revisions", 0)}


def check(state: State):
    system = """You check customer-service replies. Reply PASS only if the reply has ALL of:
1. an apology for the problem (or a thank-you, if the message is praise)
2. the ticket number that was given
3. a clear next step
Answer on one line: PASS, or FAIL: <what is missing>."""
    user = f"Ticket number: {state['ticket']}\n\nReply:\n{state['reply']}"
    return {"verdict": llm(system, user, 400)}


def revise(state: State):
    system = ("Rewrite the reply to fix the problem named. Keep everything else. "
              "Output only the revised reply.")
    user = (f"{_brief(state, state['ticket'])}\n\nCurrent reply:\n{state['reply']}\n\n"
            f"Problem: {state['verdict']}")
    return {"reply": llm(system, user, 900), "revisions": state.get("revisions", 0) + 1}


def after_check(state: State):
    failed = state.get("verdict", "").upper().startswith("FAIL")
    return "revise" if failed and state.get("revisions", 0) < 1 else END   # capped at 1


# ---------- the graph ----------

g = StateGraph(State)
for name, fn in [("classify", classify), ("sentiment_step", analyse_sentiment),
                 ("join", lambda s: {}), ("billing", billing), ("network", network),
                 ("account", account), ("other", other),
                 ("draft", draft), ("check", check), ("revise", revise)]:
    g.add_node(name, fn)

g.add_edge(START, "classify")                       # parallelisation
g.add_edge(START, "sentiment_step")
g.add_edge(["classify", "sentiment_step"], "join")  # wait for both
g.add_conditional_edges("join", lambda s: s["category"],     # routing
                        {c: c for c in CATEGORIES})
for team_node in CATEGORIES:
    g.add_edge(team_node, "draft")                  # chaining: team -> draft -> check
g.add_edge("draft", "check")
g.add_conditional_edges("check", after_check, {"revise": "revise", END: END})  # evaluator-optimizer
g.add_edge("revise", "check")

app = g.compile()


def run(complaint: str) -> dict:
    return app.invoke({"complaint": complaint, "revisions": 0})


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--graph":
        mermaid = app.get_graph().draw_mermaid()
        (EVIDENCE / "graph.mmd").write_text(mermaid, encoding="utf-8")
        print(mermaid)
        raise SystemExit
    text = " ".join(sys.argv[1:]) or "My internet has been down for two days!"
    out = run(text)
    for k in ["category", "sentiment", "team", "ticket", "verdict", "revisions", "reply"]:
        print(f"{k.upper()}: {out.get(k)}")