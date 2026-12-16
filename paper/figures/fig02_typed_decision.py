"""Figure 2: one typed decision (the A2 filter question), how the same question definition
drives both the Jev request and the LLM prompt, and the log row both produce.

Schematic; reads no data. Texts are taken from the code:
roles/a2_filter/questions.py (SPEC), engine/prompts.py (messages_for, json_schema_for),
clients/jev.py (request body), logging/schema.py (CallLog).
Run from the jev-benchmark repo root:
    python paper/figures/fig02_typed_decision.py            # writes to the paper folder
    python paper/figures/fig02_typed_decision.py --out DIR
"""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

PAPER_FIGURES = Path.home() / "Documents" / "PhD" / "Papers" / "Audit-of-Typed-Decision-Model" / "figures"

JEV = "#1F4E9E"
LLM = "#B5651D"
GREY = "#5F6B7A"
INK = "#222222"

STATE = """state = {
  "question": "<user question>",
  "passage": {
    "title": "<title>",
    "text": "<passage text>"}}"""

SPEC = """name: contains_answer_info
type: noul
instructions:
  Does `passage` contain information
  needed to answer `question`,
  possibly together with other
  passages?
criteria:
  true:  The passage states a fact
         the answer depends on,
         even if ...
  false: The passage is unrelated
         or adds nothing the
         answer uses."""

JEV_TEXT = """POST /api/alpha/decisions
{"model": "typesafe/jev-1.14",
 "state": state,
 "questions": {type, instructions,
               criteria}}
-> decision: "true"
   probabilities: {true: p, false: 1-p}"""

LLM_TEXT = """system: You answer a single decision
        question about the provided
        state. ...
user:   State: {...}
        Does `passage` contain ...?
        Choose exactly one label:
        - true: ...   - false: ...
schema: {"label": "true" | "false"}
P(label): token log-probability (M1)
          if returned; else decision only"""

LOG_TEXT = """decision
probabilities
prob_method: jev|m1|argmax
question_spec_hash
model_returned
provider_served
input/output tokens
cost_usd
latency_ms
gold_label"""


def panel(ax, x, y, w, h, title, body, color, mono=True):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.05",
                                facecolor="white", edgecolor=color, linewidth=1.0))
    ax.text(x + 0.08, y + h - 0.08, title, ha="left", va="top", fontsize=8, color=color, fontweight="bold")
    ax.text(x + 0.08, y + h - 0.30, body, ha="left", va="top", fontsize=7, color=INK,
            family="DejaVu Sans Mono" if mono else "DejaVu Sans", linespacing=1.25)


def arrow(ax, start, end, color=GREY):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=8, color=color, linewidth=0.9))


def draw(out: Path) -> Path:
    plt.rcParams.update({"font.family": "DejaVu Sans", "savefig.dpi": 400, "savefig.bbox": "tight",
                         "pdf.fonttype": 42})
    fig = plt.figure(figsize=(7.2, 3.3))
    ax = fig.add_axes((0, 0, 1, 1))  # one data unit = one inch, so text and boxes share a scale
    ax.set_xlim(0, 7.2)
    ax.set_ylim(0, 3.3)
    ax.axis("off")

    # Left: the state and the question definition (one per role, shared by every model).
    panel(ax, 0.0, 2.35, 2.45, 0.92, "State (JSON)", STATE, INK)
    panel(ax, 0.0, 0.03, 2.45, 2.22, "Question definition (A2 filter)", SPEC, INK)
    ax.text(0.08, 0.12, "one definition per role; its hash is logged",
            fontsize=7, color=GREY, ha="left", va="bottom")

    # Middle: two ways of asking the same question.
    panel(ax, 2.75, 1.9, 2.55, 1.37, "Jev: typed decision request", JEV_TEXT, JEV)
    panel(ax, 2.75, 0.03, 2.55, 1.77, "LLM: same definition as a prompt", LLM_TEXT, LLM)

    # Right: what every call leaves behind.
    panel(ax, 5.55, 0.03, 1.63, 3.24, "One log row per call", LOG_TEXT, GREY)
    ax.text(5.63, 0.12, "-> metrics and\n   bootstrap CIs", fontsize=7, color=GREY, ha="left", va="bottom",
            family="DejaVu Sans Mono")

    arrow(ax, (2.45, 1.15), (2.75, 2.55))
    arrow(ax, (2.45, 1.15), (2.75, 0.9))
    arrow(ax, (5.3, 2.55), (5.55, 2.2), JEV)
    arrow(ax, (5.3, 0.9), (5.55, 1.3), LLM)

    out.mkdir(parents=True, exist_ok=True)
    path = out / "fig02_typed_decision.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=PAPER_FIGURES)
    print(draw(parser.parse_args().out))


if __name__ == "__main__":
    main()
