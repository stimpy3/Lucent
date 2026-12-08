"""Build the training and validation report: graphs (PNG, for slides) + one PDF.

Reads only saved results (models/*/results.json, log.csv, docs/report/*.json|csv, data/splits.csv).
Validation numbers only; the test set has not been opened. Re-run any time to refresh:

  python -I scripts/make_report.py
Writes docs/report/figures/*.png and docs/report/Lucent_training_report.pdf (+ copy to Downloads).

Every page has the same caption layout, in plain words:
  Why this matters / How to read it / What we learned
"""
import csv
import json
import shutil
import sys
import textwrap
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

M = ROOT / "models"
REP = ROOT / "docs" / "report"
FIG = REP / "figures"
PDF = REP / "Lucent_training_report.pdf"
DOWNLOADS = Path.home() / "Downloads"

C = {"calm": "#2E7D6B", "angry": "#D9822B", "distressed": "#B03A48", "gru": "#3B5BA9", "lstm": "#7A5AA6",
     "none": "#8C8C8C", "ege": "#C9A227", "chance": "#BBBBBB", "good": "#2E7D6B", "bad": "#B03A48",
     "ink": "#222222", "muted": "#666666", "light": "#9AA7C7"}
plt.rcParams.update({"font.size": 12, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titleweight": "bold", "axes.titlesize": 13, "figure.dpi": 110})
PHONE = ["amrnb_clean", "amrnb_20", "amrnb_10"]
COND_LABEL = {"clean": "Studio\nquality", "amrnb_clean": "Phone line,\nquiet room", "amrnb_20": "Phone line,\nsome noise",
              "amrnb_10": "Phone line,\nloud noise"}
SEEDS = [42, 1, 2]
UAR_PLAIN = ("Score (UAR) = for each emotion, the share of clips the model gets right, averaged over calm, angry and "
             "distressed. 0.33 = guessing, 1.0 = perfect.")


def jload(p):
    p = Path(p)
    return json.load(open(p)) if p.exists() else None


def log(name):
    p = M / name / "log.csv"
    return list(csv.DictReader(open(p))) if p.exists() else []


def new_fig(title):
    fig = plt.figure(figsize=(11.69, 8.27))
    fig.suptitle(title, x=0.04, y=0.965, ha="left", fontsize=18, fontweight="bold", color=C["ink"])
    fig.subplots_adjust(left=0.08, right=0.95, top=0.86, bottom=0.36)
    return fig


def page(pdf, fig, name, why, read, learned):
    """Save the figure as a PNG (graph only) and as a PDF page with a 3-part plain-English caption."""
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / f"{name}.png", dpi=200, bbox_inches="tight")
    y = 0.255
    for label, text in [("Why this matters", why), ("How to read it", read), ("What we learned", learned)]:
        lines = textwrap.wrap(text, 112)
        fig.text(0.04, y, label, fontsize=11, fontweight="bold", color=C["ink"], va="top")
        fig.text(0.215, y, "\n".join(lines), fontsize=11, color=C["ink"], va="top", linespacing=1.35)
        y -= 0.022 * max(len(lines), 1) + 0.025
    pdf.savefig(fig)
    plt.close(fig)


def label_bars(ax, xs, vals, fmt, dy):
    for x, v in zip(xs, vals):
        ax.text(x, v + dy, fmt(v), ha="center", fontweight="bold", fontsize=12)


# ---------------------------------------------------------------- pages
def title_page(pdf, lines):
    fig = plt.figure(figsize=(11.69, 8.27))
    fig.text(0.06, 0.83, "Lucent", fontsize=38, fontweight="bold", color=C["ink"])
    fig.text(0.06, 0.77, "How the distress detector was trained and checked", fontsize=19, color=C["muted"])
    fig.text(0.06, 0.725, "Team ReBased · Perfios × Techfest IIT Bombay · 8 Dec 2026", fontsize=11, color=C["muted"])
    y = 0.64
    fig.text(0.06, y, "In short", fontsize=15, fontweight="bold")
    for line in lines:
        for k, part in enumerate(textwrap.wrap(line, 105)):
            y -= 0.045
            fig.text(0.07, y, ("•  " if k == 0 else "    ") + part, fontsize=12.5, color=C["ink"])
    rows = csv.DictReader(open(ROOT / "data" / "splits.csv", encoding="utf-8"))
    n_test = len({(r["dataset"], r["speaker"]) for r in rows
                  if r["split"] == "test" and r["state"] in ("calm", "angry", "distressed")})
    fig.text(0.06, 0.07, "All numbers are from validation people: people the model never trained on. A separate test "
             f"group ({n_test} more people) stays locked until 11 Dec,\nso the final score is on people nobody has "
             "looked at or tuned on.", fontsize=10.5, color=C["muted"])
    pdf.savefig(fig)
    plt.close(fig)


def pipeline_page(pdf):
    fig = new_fig("1. What Lucent does, step by step")
    ax = fig.add_axes([0.03, 0.42, 0.94, 0.42])
    ax.axis("off")
    boxes = [("Borrower's\nvoice", "the phone call"), ("WavLM", "turns sound into\nnumbers, every 0.1 s"),
             ("GRU\n(memory)", "says calm, angry or\ndistressed, every second"),
             ("Safety latch", "fixed rule: hands off\nto a human")]
    n = len(boxes)
    w = 1 / n - 0.06
    for i, (t, s) in enumerate(boxes):
        x = i / n + 0.02
        col = C["distressed"] if t == "Safety latch" else (C["gru"] if "GRU" in t else "#4A4A4A")
        ax.add_patch(FancyBboxPatch((x, 0.45), w, 0.4, boxstyle="round,pad=0.01", fc=col, ec="none"))
        ax.text(x + w / 2, 0.65, t, ha="center", va="center", color="white", fontsize=15, fontweight="bold")
        ax.text(x + w / 2, 0.36, s, ha="center", va="top", color=C["ink"], fontsize=12)
        if i < n - 1:
            ax.annotate("", xy=((i + 1) / n + 0.015, 0.65), xytext=(x + w + 0.005, 0.65),
                        arrowprops=dict(arrowstyle="-|>", color=C["muted"], lw=2.2))
    page(pdf, fig, "01_pipeline",
         "A debt-collection bot must stop pushing for payment when a borrower is distressed, and hand the call to a human.",
         "Left to right: the voice goes in, the model says how the person sounds every second, and a fixed safety rule "
         "decides when to hand off.",
         "The AI only reports how the person sounds. The handoff decision is plain code that can be tested; the AI can "
         "never choose to keep pressuring a distressed person.")


def split_page(pdf):
    rows = [r for r in csv.DictReader(open(ROOT / "data" / "splits.csv", encoding="utf-8"))
            if r["state"] in ("calm", "angry", "distressed")]
    clips, people = Counter(), defaultdict(set)
    for r in rows:
        clips[(r["split"], r["state"])] += 1
        people[r["split"]].add((r["dataset"], r["speaker"]))
    fig = new_fig("2. Three separate groups of people")
    ax = fig.add_subplot(1, 1, 1)
    splits = ["train", "val", "test"]
    lab = {"train": "Training\n(model learns)", "val": "Validation\n(we check and choose)",
           "test": "Test\n(locked until 11 Dec)"}
    bottom = np.zeros(3)
    for st in ("calm", "angry", "distressed"):
        v = np.array([clips[(s, st)] for s in splits])
        ax.bar([lab[s] for s in splits], v, bottom=bottom, color=C[st], label=st, width=0.55)
        bottom += v
    for i, s in enumerate(splits):
        ax.text(i, bottom[i] + 200, f"{int(bottom[i]):,} clips · {len(people[s])} people", ha="center", fontsize=12)
    ax.set_ylabel("voice clips")
    ax.set_ylim(0, bottom.max() * 1.15)
    ax.legend(frameon=False, title="emotion in the clip")
    page(pdf, fig, "02_split",
         "A model can cheat by recognising a person's voice instead of their emotion. Testing on new people stops that.",
         "Each bar is one group; colours show how many clips are calm, angry or distressed (distressed = sad or fearful "
         "acting).",
         "Every person is in exactly one group. We train on the first, make every choice on the second, and open the "
         "third only once at the end.")


def seeds_table():
    out = {}
    for name, base in [("GRU", "gru"), ("GRU, softer weights", "gru_sqrt"), ("LSTM", "lstm"), ("No memory", "nomem")]:
        rs = [r for r in (jload(M / f"{base}_s{s}" / "results.json") for s in SEEDS) if r]
        if rs:
            out[name] = {"select": [r["val_select_uar"] for r in rs],
                         "cond": {c: [r["val"][c]["uar"] for r in rs] for c in ["clean"] + PHONE},
                         "calm20": [r["val"]["amrnb_20"]["recall"]["calm"] for r in rs]}
    return out


def clip_models_page(pdf, st, ege):
    fig = new_fig("3. How well each model recognises emotion in short clips")
    ax = fig.add_subplot(1, 1, 1)
    names = list(st)
    cols = [C["gru"], C["light"], C["lstm"], C["none"]][: len(names)]
    means = [np.mean(st[n]["select"]) for n in names]
    ax.bar(range(len(names)), means, color=cols, width=0.6)
    for i, n in enumerate(names):
        ax.scatter([i] * len(st[n]["select"]), st[n]["select"], color="black", s=14, zorder=3)
    label_bars(ax, range(len(names)), means, lambda v: f"{v:.2f}", 0.03)
    if ege:
        ax.bar(len(names), ege["val"]["select_uar"], color=C["ege"], width=0.6)
        label_bars(ax, [len(names)], [ege["val"]["select_uar"]], lambda v: f"{v:.2f}", 0.03)
        names = names + ["Simple model\n(eGeMAPS)"]
    ax.axhline(1 / 3, color=C["chance"], ls="--")
    ax.set_xlim(-0.5, len(names) - 0.5)
    fig.subplots_adjust(right=0.89)
    ax.text(len(names) - 0.45, 1 / 3, "guessing", color=C["muted"], ha="left", va="center", clip_on=False)
    ax.set_xticks(range(len(names)), names)
    ax.set_ylim(0, 1)
    ax.set_ylabel("score (UAR) on phone audio")
    page(pdf, fig, "03_clip_models",
         "Before building anything bigger, the model must reliably tell calm, angry and distressed apart in 3-second clips, "
         "on people it never heard. " + UAR_PLAIN,
         "Each bar is one model, scored on validation people. Black dots are 3 separate training runs; the bar is their "
         "average. The yellow bar is a simple, classic method for comparison.",
         "Our models score about 0.78; the simple method 0.55. The 3 runs agree closely, so the result is not luck. In "
         "a 3-second clip, memory makes no difference (that comes later, in whole calls).")


def noise_page(pdf, st, ege):
    fig = new_fig("4. Does phone audio and background noise hurt it?")
    ax = fig.add_subplot(1, 1, 1)
    conds = ["clean"] + PHONE
    x = np.arange(len(conds))
    g = st.get("GRU")
    if g:
        m = [np.mean(g["cond"][c]) for c in conds]
        ax.plot(x, m, marker="o", lw=3, color=C["gru"], label="Our model")
        for i, v in enumerate(m):
            ax.text(i, v + 0.025, f"{v:.2f}", ha="center", color=C["gru"], fontweight="bold")
    if ege:
        m = [ege["val"][c]["uar"] for c in conds]
        ax.plot(x, m, marker="s", lw=3, color=C["ege"], label="Simple model (eGeMAPS)")
        for i, v in enumerate(m):
            ax.text(i, v - 0.05, f"{v:.2f}", ha="center", color=C["ege"], fontweight="bold")
    ax.axhline(1 / 3, color=C["chance"], ls="--")
    ax.text(len(conds) - 1, 1 / 3 + 0.012, "guessing", color=C["muted"], ha="right")
    ax.set_xticks(x, [COND_LABEL[c] for c in conds])
    ax.set_ylim(0.3, 1)
    ax.set_ylabel("score (UAR)")
    ax.legend(frameon=False, loc="upper right")
    page(pdf, fig, "04_noise",
         "Real collection calls are on mobile phones, often with traffic or people in the background. We trained on "
         "phone-quality copies of every clip for this reason.",
         "Left: studio-quality audio. Moving right: the same clips through a mobile phone line, then with more and more "
         "background noise. " + UAR_PLAIN,
         "Our model drops only from 0.82 to 0.75 in loud noise. The simple model is lower everywhere and drops more.")


def weights_page(pdf, st):
    if "GRU" not in st or "GRU, softer weights" not in st:
        return
    fig = new_fig("5. Treating rare emotions fairly without over-doing it")
    a, b = st["GRU"], st["GRU, softer weights"]
    ax = fig.add_subplot(1, 2, 1)
    v = [np.mean(a["calm20"]), np.mean(b["calm20"])]
    ax.bar([0, 1], v, color=[C["gru"], C["calm"]], width=0.55)
    label_bars(ax, [0, 1], v, lambda z: f"{z:.2f}", 0.03)
    ax.set_xticks([0, 1], ["Strong\nweights", "Softer\nweights"])
    ax.set_ylim(0, 1)
    ax.set_title("Calm people recognised as calm\n(share of calm clips)")
    ax2 = fig.add_subplot(1, 2, 2)
    v = [np.mean(a["select"]), np.mean(b["select"])]
    ax2.bar([0, 1], v, color=[C["gru"], C["calm"]], width=0.55)
    label_bars(ax2, [0, 1], v, lambda z: f"{z:.2f}", 0.03)
    ax2.set_xticks([0, 1], ["Strong\nweights", "Softer\nweights"])
    ax2.set_ylim(0, 1)
    ax2.set_title("Overall score (UAR)")
    page(pdf, fig, "05_weights",
         "There are fewer angry and distressed clips than calm ones, so we tell the model that mistakes on the rare "
         "emotions count more ('weights'). Too strong, and it starts calling calm people upset.",
         "Left: of all calm clips, the share recognised as calm. Right: the overall score (UAR = how well each emotion "
         "is recognised, averaged over the three; 0.33 = guessing). Both are averages of 3 training runs.",
         "Softer weights recognise calm people better (0.69 → 0.73) with the same overall score. Fewer calm borrowers "
         "would be mistaken for upset ones.")


def training_curve_page(pdf):
    g = log("gru_s42")
    if not g:
        return
    fig = new_fig("6. Training: when do we stop?")
    ax = fig.add_subplot(1, 1, 1)
    ep = [int(r["epoch"]) for r in g]
    v = [float(r["val_select_uar"]) for r in g]
    ax.plot(ep, v, marker="o", lw=2.5, color=C["gru"])
    b = int(np.argmax(v))
    ax.scatter([ep[b]], [v[b]], marker="*", s=420, color=C["good"], zorder=4)
    ax.annotate(f"best round ({ep[b]}): kept", (ep[b], v[b]), xytext=(ep[b] + 1.5, v[b] + 0.04), fontsize=12,
                color=C["good"], arrowprops=dict(arrowstyle="-", color=C["good"]))
    ax.axvspan(ep[b] + 0.5, ep[-1] + 0.5, color=C["chance"], alpha=0.25)
    ax.text((ep[b] + ep[-1]) / 2 + 0.5, min(v) + 0.01, "no better for 6 rounds\n→ stop", ha="center",
            color=C["muted"], fontsize=12)
    ax.set_xlabel("training round")
    ax.set_ylabel("score (UAR) on validation people")
    ax.set_ylim(min(v) - 0.05, max(v) + 0.08)
    page(pdf, fig, "06_training",
         "A model that trains too long starts memorising its training people instead of learning emotions, and gets "
         "worse on new people.",
         "Each dot is the score on validation people (never trained on) after one round of training.",
         "The score climbs quickly, then stops improving. We keep the model from the best round and stop after 6 rounds "
         "with no gain. The choice is made on validation people only, never on the locked test group.")


def calls_page(pdf):
    fig = new_fig("7. Practice calls: testing a whole conversation, not one clip")
    ax = fig.add_subplot(1, 1, 1)
    stories = [("Stays calm", [("calm", 20, "calm start"), ("calm", 40, "")]),
               ("Gets angry, calms down", [("calm", 20, "calm start"), ("angry", 14, "angry"), ("calm", 15, "calm")]),
               ("Becomes distressed", [("calm", 20, "calm start"), ("distressed", 18, "distressed")]),
               ("Angry, then distressed", [("calm", 20, "calm start"), ("angry", 14, "angry"),
                                           ("distressed", 18, "distressed")]),
               ("Distressed, then calm", [("calm", 20, "calm start"), ("distressed", 15, "distressed"),
                                          ("calm", 15, "calm")])]
    for i, (name, segs) in enumerate(stories):
        y = len(stories) - i
        t = 0
        for st, d, lbl in segs:
            ax.barh(y, d, left=t, color=C[st], height=0.6, edgecolor="white")
            if lbl:
                ax.text(t + d / 2, y, lbl, ha="center", va="center", color="white", fontsize=11)
            t += d
    ax.set_yticks([len(stories) - i for i in range(len(stories))], [s[0] for s in stories], fontsize=12)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.set_xlim(0, 70)
    ax.set_xlabel("seconds into the call (example)")
    fig.subplots_adjust(left=0.22)
    page(pdf, fig, "07_practice_calls",
         "Lucent listens to whole calls, where a person's mood changes. Our clips are only 3 seconds long and hold one "
         "emotion each, so we built practice calls to test the full system: does it hand off when it should, and only "
         "then?",
         "Each row is one kind of practice call, made by joining one person's clips in a row. Colours show the true "
         "emotion over time, so we know the right answer at every second.",
         "We built 288 practice calls (12 each) from the 24 validation people who have enough clips to make a call, "
         "and 2,000 new ones from training people for every training round. Each second, the model's reading goes into the real safety rule, so we can count correct and "
         "wrong handoffs.")


def avg_calls(name):
    r = [x for x in log(name) if int(x["epoch"]) >= 5]
    if not r:
        return None
    f = lambda k: float(np.mean([float(x[k]) for x in r]))  # noqa: E731
    return {"uar": f("second_uar"), "flips": f("flips_per_min"), "false": f("latch_false"), "caught": f("latch_caught")}


def three_bars(fig, rows):
    for j, (k, lbl) in enumerate([("uar", "Right each second (UAR)"),
                                  ("flips", "Changes of mind per minute\n(lower = steadier)"),
                                  ("false", "Wrong handoffs\n(of 288 calls, lower = better)")]):
        ax = fig.add_subplot(1, 3, j + 1)
        v = [r[1][k] for r in rows]
        ax.bar(range(len(rows)), v, color=[r[2] for r in rows], width=0.6)
        fmt = (lambda z: f"{z:.2f}") if k == "uar" else (lambda z: f"{z:.1f}") if k == "flips" else (lambda z: f"{z:.0f}")
        label_bars(ax, range(len(rows)), v, fmt, max(v) * 0.02)
        ax.set_xticks(range(len(rows)), [r[0].replace(", ", ",\n").replace(" (GRU)", "\n(GRU)") for r in rows],
                      fontsize=10 if len(rows) > 2 else 11)
        ax.set_title(lbl, fontsize=12)
        ax.set_ylim(0, 1 if k == "uar" else max(v) * 1.18)


def memory_page(pdf):
    nm = jload(M / "calls_eval_nomem_s42" / "results.json")
    rows = [("No memory,\nclips only", nm and {"uar": nm["val_calls"]["second_uar"], "flips": nm["val_calls"]["flips_per_min"],
                                                "false": nm["val_calls"]["latch_false_calls"]}, C["none"]),
            ("No memory,\npractice calls", avg_calls("calls_nomem_init_s42"), "#B5B5B5"),
            ("Memory (GRU),\npractice calls", avg_calls("calls_gru_init_s42"), C["gru"])]
    rows = [r for r in rows if r[1]]
    fig = new_fig("8. Does memory help in whole calls? First check")
    three_bars(fig, rows)
    page(pdf, fig, "08_memory_first",
         "A model with memory (GRU) remembers how the call has gone so far. It should be steadier than one that only "
         "hears the last 3 seconds.",
         "Three models on the same 288 practice calls. 'Practice calls' = trained on practice calls too. Middle bar: "
         "the no-memory model got the same extra training, to see whether memory or the extra training made the "
         "difference.",
         "Memory roughly halved the changes of mind and the wrong handoffs. But the next page shows part of this came "
         "from a shortcut, so we fixed it and checked again (page 10).")


def shortcut_page(pdf):
    from tune_latch import readings
    curves = {}
    for name, lbl in [("calls_gru_init_s42", "Before the fix"), ("calls_gru_varied_s42", "After the fix")]:
        if not (M / name / "best.pt").exists():
            continue
        calls, probs = readings(M / name, "varied")
        by_t = defaultdict(list)
        for c, p in zip(calls, probs):
            if c["story"] == "calm":
                for s in range(len(p)):
                    by_t[s // 5].append(p[s, 2])
        ks = sorted(k for k in by_t if len(by_t[k]) >= 200 and k * 5 < 90)
        curves[lbl] = ([k * 5 + 2.5 for k in ks], [100 * float(np.mean(by_t[k])) for k in ks])
    if not curves:
        return
    fig = new_fig("9. A hidden shortcut: the model was watching the clock")
    ax = fig.add_subplot(1, 1, 1)
    for (lbl, (x, y)), col in zip(curves.items(), [C["bad"], C["good"]]):
        ax.plot(x, y, marker="o", lw=3, color=col, label=lbl)
    ax.axvspan(15, 25, color=C["distressed"], alpha=0.1)
    ax.text(20, 24.5, "where distress usually began\nin our first practice calls", ha="center", color=C["distressed"],
            fontsize=11, va="top")
    ax.set_ylim(0, 25)
    ax.set_xlabel("seconds into a call where the person stays calm the whole time")
    ax.set_ylabel("model's 'distressed' reading (%)")
    ax.legend(frameon=False, loc="lower right")
    page(pdf, fig, "09_timing_shortcut",
         "In our first practice calls, the calm start always lasted 15–25 seconds, and distress often began right after. "
         "The model noticed this pattern and started expecting distress at that time, even when the person stayed calm. "
         "That caused many wrong handoffs.",
         "Calls where the person is calm all the way through. Red: the first model; its 'distressed' reading jumps "
         "around 15–20 s although nothing changed in the voice. Green: the fixed model.",
         "Fix: we made the calm start a random length (5 to 60 s), added calls that go from distressed back to calm, "
         "and retrained. The green line is now level: the time in the call no longer matters. But it sits at about 13% "
         "all call long, so calm people still get some 'distressed' readings (see page 13).")


def memory_varied_page(pdf):
    rows = [("No memory", avg_calls("calls_nomem_varied_s42"), C["none"]),
            ("Memory (GRU)", avg_calls("calls_gru_varied_s42"), C["gru"])]
    if not all(r[1] for r in rows):
        return
    a, b = rows[0][1], rows[1][1]
    fig = new_fig("10. Memory checked again, after the fix: it still helps")
    three_bars(fig, rows)
    page(pdf, fig, "10_memory_recheck",
         "Only the memory model could watch the clock, so the shortcut might have been the real reason it won on page 8.",
         "Both models retrained the same way on the new random-timing practice calls, and scored on new practice calls "
         "from the 24 validation people.",
         f"Memory still wins: {1 - b['flips'] / a['flips']:.0%} fewer changes of mind and "
         f"{1 - b['false'] / a['false']:.0%} fewer wrong handoffs. The gap is smaller than on page 8, because the "
         f"shortcut had made it look bigger.")


def latch_page(pdf, tag):
    ch = jload(REP / f"latch_choice{tag}.json")
    if not ch or "options_by_worst_half" not in ch:
        return
    opts = ch["options_by_worst_half"]
    labels = {"0.95": "Keep current rule", "0.94": "Count 'distressed'\nonly if ≥ 80% sure",
              "0.9": "Most aggressive\nsetting"}
    keys = [k for k in ("0.95", "0.94", "0.9") if k in opts]
    cols = [C["gru"], C["light"], C["chance"]][: len(keys)]
    fig = new_fig("11. Can the handoff rule alone fix the wrong handoffs? Not safely")
    ax = fig.add_subplot(1, 2, 1)
    v = [opts[k]["false"] for k in keys]
    ax.bar(range(len(keys)), v, color=cols, width=0.6)
    label_bars(ax, range(len(keys)), v, lambda z: f"{z:.0f}", 2)
    ax.set_xticks(range(len(keys)), [labels[k] for k in keys], fontsize=10.5)
    ax.set_title("Wrong handoffs (of 288 calls)")
    ax.set_ylim(0, max(v) * 1.2)
    ax2 = fig.add_subplot(1, 2, 2)
    v = [100 * opts[k]["worst_half_caught"] for k in keys]
    ax2.bar(range(len(keys)), v, color=cols, width=0.6)
    label_bars(ax2, range(len(keys)), v, lambda z: f"{z:.0f}%", 0.6)
    ax2.axhline(95, color=C["bad"], ls="--")
    ax2.text(len(keys) - 0.5, 95.6, "safety target: 95%", ha="right", color=C["bad"], fontsize=11)
    ax2.set_xticks(range(len(keys)), [labels[k] for k in keys], fontsize=10.5)
    ax2.set_title("Distress caught, on people the setting\nwas NOT chosen on (worse half)")
    ax2.set_ylim(80, 102)
    h = ch.get("held_out", {})
    page(pdf, fig, "11_latch_options",
         "The handoff rule has dials (how sure the model must be, how many bad seconds in a row). Turning them can cut "
         "wrong handoffs, but might also miss real distress, which is the worse mistake.",
         "We tried 192 dial settings on the validation people. To check for luck, we split them into two groups of 12: "
         "choose a setting on one group, then score it on the other group it never saw. Right chart = that unseen score.",
         f"Settings that cut wrong handoffs (left) miss more distress on unseen people (right). Chosen on one half and "
         f"scored on the other, the best-looking setting caught only {100 * h.get('caught', 0):.0f}% of distress. "
         f"Decision for now: keep the current rule (safest); fix wrong handoffs in the model instead (page 13).")


def example_call_page(pdf, model):
    from tune_latch import bad_flags, close_time, first_distress, readings
    if not (M / model / "best.pt").exists():
        return
    calls, probs = readings(M / model, "varied")
    pick = None
    for c, p in zip(calls, probs):
        if c["story"] != "angry_distress":
            continue
        t = close_time(bad_flags(p, 0.5, 0.0)[0], 2, 3)
        f = first_distress(c)
        if t is not None and t >= f and t - f < 4:
            pick = (c, p, t, f)
            break
    if not pick:
        return
    c, ps, t, f = pick
    fig = new_fig("12. One practice call, second by second")
    ax = fig.add_subplot(1, 1, 1)
    sec = np.arange(1, len(ps) + 1)
    for st, a, b in c["segments"]:
        ax.axvspan(a, b, color=C[st], alpha=0.12)
        ax.text((a + b) / 2, 106, f"truly {st}", ha="center", color=C[st], fontsize=12, fontweight="bold")
    for k, st in enumerate(["calm", "angry", "distressed"]):
        ax.plot(sec, 100 * ps[:, k], color=C[st], lw=2.5, label=f"model says {st}")
    ax.axvline(t, color="black", lw=2)
    ax.text(t - 0.7, 45, f"handed to a human\nat {t} s ({t - f:.0f} s after\ndistress began)", fontsize=11.5,
            ha="right")
    ax.set_ylim(0, 112)
    ax.set_xlabel("seconds into the call")
    ax.set_ylabel("model's reading (%)")
    ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0, 1.02), ncol=3)
    page(pdf, fig, "12_example_call",
         "This shows the whole system working on one call from a person the model never trained on.",
         "Shaded areas show the person's true emotion. Each line is how sure the model is of one emotion at each "
         "second. The black line is the moment the call is handed to a human.",
         "Anger alone does not hand the call off (the bot slows down and is polite instead). When distress starts, the "
         "handoff follows within seconds, and nothing can undo it for the rest of the call.")


def people_page(pdf, model):
    from tune_latch import bad_flags, close_time, first_distress, readings
    if not (M / model / "best.pt").exists():
        return
    calls, probs = readings(M / model, "varied")
    per, calmd = Counter(), defaultdict(list)
    for c, p in zip(calls, probs):
        k = tuple(c["speaker"])
        t = close_time(bad_flags(p, 0.5, 0.0)[0], 2, 3)
        f = first_distress(c)
        per[k] += int(t is not None and (f is None or t < f))
        calmd[k].append((p[: int(c["segments"][0][2])].argmax(1) == 2).mean())
    keys = sorted(per, key=lambda k: -per[k])
    tot = sum(per.values())
    top3 = sum(per[k] for k in keys[:3])
    zero = sum(1 for k in keys if per[k] == 0)
    top3_calm = 100 * np.mean([np.mean(calmd[k]) for k in keys[:3]])
    rest_calm = 100 * np.mean([np.mean(calmd[k]) for k in keys[3:]])
    fig = new_fig("13. Where do the wrong handoffs come from?")
    ax = fig.add_subplot(1, 1, 1)
    cols = [C["bad"] if i < 3 else C["chance"] for i in range(len(keys))]
    ax.bar(range(len(keys)), [per[k] for k in keys], color=cols, width=0.75)
    ax.set_xticks(range(len(keys)), [f"{i + 1}" for i in range(len(keys))], fontsize=10)
    ax.set_xlabel("the 24 validation people (anonymous), most mistakes first")
    ax.set_ylabel("calls wrongly handed off (out of their 12)")
    ax.text(3, max(per.values()) + 0.6, "red: 3 people whose calm voice is often read as distressed", ha="left",
            color=C["bad"], fontsize=12.5, fontweight="bold")
    dg = jload(REP / "latch_diagnosis_varied.json") or {}
    opening = dg.get("during", {}).get("opening calm", 0)
    by_dist = sum(v for k, v in dg.get("cause", {}).items() if k != "only unsure readings")
    ax.set_ylim(0, max(per.values()) + 2)
    page(pdf, fig, "13_mistakes_by_person",
         "Wrong handoffs are the main problem left (page 11). To fix them we first need to know where they come from.",
         "Each bar is one validation person: how many of their 12 practice calls were handed off before any distress "
         "(current handoff rule).",
         f"{opening} of {tot} wrong handoffs happen in the calm opening, and {by_dist} are set off by 'distressed' "
         f"readings. Most people ({len(keys) - zero} of 24) have at least one. 3 people stand out: while calm, they are "
         f"read as distressed {top3_calm:.0f}% of the time (everyone else: {rest_calm:.0f}%), so their normal voice "
         f"sounds distressed to the model. For the others, a few short wrong seconds are enough to set off the rule. "
         f"Next fix, to be tested: compare each borrower with their own first seconds (personal baseline). We do not "
         f"yet know how many mistakes it removes.")


def summary_lines(st, ege):
    out = []
    if st:
        out.append(f"Recognises calm / angry / distressed in short phone-quality clips with a score of "
                   f"{np.mean(st['GRU']['select']):.2f} (guessing = 0.33), steady across 3 training runs.")
    if ege:
        out.append(f"Clearly better than a simple classic method ({ege['val']['select_uar']:.2f}), and holds up in "
                   f"background noise.")
    out.append("In whole calls, memory makes readings steadier and cuts wrong handoffs; checked twice.")
    out.append("We found and removed a hidden shortcut: the model had learned when distress usually starts in our "
               "practice calls.")
    out.append("Wrong handoffs remain the main problem. Changing the handoff rule alone was not safe; the next fix is "
               "comparing each borrower with their own normal voice.")
    return out


def main():
    st = seeds_table()
    ege = jload(REP / "egemaps_results.json")
    model = "calls_gru_varied_s42"
    REP.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    for old in FIG.glob("*.png"):
        old.unlink()
    with PdfPages(PDF) as pdf:
        title_page(pdf, summary_lines(st, ege))
        pipeline_page(pdf)
        split_page(pdf)
        clip_models_page(pdf, st, ege)
        noise_page(pdf, st, ege)
        weights_page(pdf, st)
        training_curve_page(pdf)
        calls_page(pdf)
        memory_page(pdf)
        shortcut_page(pdf)
        memory_varied_page(pdf)
        latch_page(pdf, "_varied")
        example_call_page(pdf, model)
        people_page(pdf, model)
    DOWNLOADS.mkdir(exist_ok=True)
    shutil.copy(PDF, DOWNLOADS / PDF.name)
    print(f"wrote {PDF} ({len(list(FIG.glob('*.png')))} figures) and copied to {DOWNLOADS}")


if __name__ == "__main__":
    main()
