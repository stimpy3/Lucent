"""Team handover PDF (9 Dec): what Lucent is, how the model works, data, results, and what the team does next.

Graphs come only from saved results (models/*/results.json, docs/report/*.json, data/splits.csv), never typed in.
Validation numbers only: the locked test set has not been opened.

  python -I scripts/make_handover.py   -> docs/report/Lucent_handover.pdf
"""
import csv
import json
import sys
import textwrap
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402
from rescore_live_calls import score  # noqa: E402

REP = ROOT / "docs" / "report"
OUT = REP / "Lucent_handover.pdf"
C = {"calm": "#2E7D6B", "angry": "#D9822B", "distressed": "#B03A48", "ours": "#3B5BA9", "old": "#9AA7C7",
     "other": "#8C8C8C", "ink": "#222222", "muted": "#666666", "line": "#DDDDDD", "soft": "#F3F5FA",
     "good": "#2E7D6B", "bad": "#B03A48", "warn": "#C9A227"}
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titleweight": "bold", "axes.titlesize": 11})
W, H = 8.27, 11.69   # A4
PNG_DIR = sys.argv[1] if len(sys.argv) > 1 else None   # optional: also save each page as PNG here
L, R = 0.07, 0.93


def jload(p):
    return json.load(open(p))


class Page:
    def __init__(self, pdf, title, n):
        self.pdf, self.fig, self.y = pdf, plt.figure(figsize=(W, H)), 0.95
        self.fig.text(L, self.y, title, fontsize=17, weight="bold", color=C["ink"], va="top")
        self.fig.text(R, 0.025, f"Lucent handover · 9 Dec 2026 · page {n}", fontsize=8, color=C["muted"], ha="right")
        self.y -= 0.045

    def h(self, text):
        self.y -= 0.008
        self.fig.text(L, self.y, text, fontsize=12, weight="bold", color=C["ours"], va="top")
        self.y -= 0.027

    def p(self, text, size=10, width=100, color=None, indent=0.0, bold=False):
        for line in textwrap.wrap(text, width):
            self.fig.text(L + indent, self.y, line, fontsize=size, va="top", color=color or C["ink"],
                          weight="bold" if bold else "normal")
            self.y -= 0.0175 * size / 10
        self.y -= 0.006

    def bullets(self, items, size=10, width=96):
        for it in items:
            lines = textwrap.wrap(it, width)
            self.fig.text(L + 0.005, self.y, "•", fontsize=size, va="top")
            for line in lines:
                self.fig.text(L + 0.025, self.y, line, fontsize=size, va="top", color=C["ink"])
                self.y -= 0.0172 * size / 10
            self.y -= 0.004
        self.y -= 0.004

    def table(self, header, rows, widths, size=8.6, wrap=None, row_gap=0.004, colors=None, row_bg=None):
        """Simple drawn table. widths = fraction of text width per column; wrap = chars per column."""
        tw = R - L
        xs = np.cumsum([0] + widths[:-1]) * tw + L
        wrap = wrap or [max(8, int(w * 100 * 8.6 / size)) for w in widths]
        lh = 0.0148 * size / 8.6

        def draw(cells, bold, bg):
            parts = [textwrap.wrap(str(c), wr) or [""] for c, wr in zip(cells, wrap)]
            n = max(len(x) for x in parts)
            hgt = n * lh + row_gap * 2
            if bg:
                self.fig.patches.append(plt.Rectangle((L - 0.005, self.y - hgt + 0.002), tw + 0.01, hgt,
                                                      transform=self.fig.transFigure, color=bg, zorder=0))
            for j, (x, lines) in enumerate(zip(xs, parts)):
                col = (colors or {}).get((cells[0], j)) if not bold else None
                for k, line in enumerate(lines):
                    self.fig.text(x, self.y - row_gap - k * lh, line, fontsize=size, va="top",
                                  weight="bold" if bold else "normal", color=col or C["ink"])
            self.y -= hgt
            self.fig.lines.append(plt.Line2D([L - 0.005, R + 0.005], [self.y + 0.001] * 2,
                                             transform=self.fig.transFigure, color=C["line"], lw=0.6))
        draw(header, True, "#E6EAF4")
        for i, r in enumerate(rows):
            draw(r, False, row_bg[i] if row_bg else (C["soft"] if i % 2 else None))
        self.y -= 0.012

    def axes(self, height, left=L + 0.06, right=R):
        self.y -= 0.025                       # room for the axes title
        ax = self.fig.add_axes([left, self.y - height, right - left, height])
        self.y -= height + 0.045
        return ax

    def done(self):
        self.pdf.savefig(self.fig)
        if PNG_DIR:      # page previews for checking the layout
            self.fig.savefig(Path(PNG_DIR) / f"page_{len(list(Path(PNG_DIR).glob('page_*.png'))) + 1:02d}.png", dpi=80)
        plt.close(self.fig)


def bar_labels(ax, bars, fmt):
    for b in bars:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height(), fmt.format(b.get_height()), ha="center",
                va="bottom", fontsize=9)


# ---------------------------------------------------------------- pages
def p1_cover(pdf):
    pg = Page(pdf, "Lucent: handover for the team", 1)
    pg.p("Team ReBased · Perfios × Techfest IIT Bombay · finals 15–18 Dec 2026 · Problem 1: paralinguistic state "
         "detection from voice, not transcript", 9.5, color=C["muted"])
    pg.h("What Lucent is, in one line")
    pg.p("A debt-collection bot is talking to a borrower. Lucent listens to the borrower's VOICE (not their words) "
         "and, every second, says how they sound: calm, angry or distressed. If they sound distressed, it stops the "
         "bot and hands the call to a human, and nothing can undo that.", 11)
    pg.h("Why it matters (from the brief)")
    pg.bullets(["\"I'll pay next week\" said calmly and the same words said with a shaky voice mean different things. "
                "A transcript cannot tell them apart; the voice can.",
                "A borrower in real hardship must go to a human at once and must never be pushed by a bot. The "
                "brief wants this enforced in code.",
                "The brief calls it 'Agentic AI': perceive (listen), reason (what state), decide (what action), "
                "act (change the bot's behaviour, or hand off)."])
    pg.h("The parts, as of 9 Dec")
    pg.table(["Part", "What it does", "Status"],
             [["The model (the brain)", "Voice -> calm / angry / distressed, plus energy (arousal) and mood "
               "(valence), every second", "Done. Model work stops here"],
              ["Safety latch", "2 bad seconds out of 3 -> hand off to a human, locked for the rest of the call",
               "Done, stress-tested"],
              ["Action ladder", "Tense -> slow down; tense 20 s -> offer restructuring; no payment push for 60 s "
               "after tension", "Done (values not tuned)"],
              ["Stressed / resigned", "Rules comparing the borrower with their own first 15 s", "Shown only, not tuned"],
              ["Sound tagger", "Hears crying, sighs, sneezes, coughs", "Shown only; crying handoff switched off"],
              ["Live dashboard", "Mic or file -> live readings, actions, handoff alert", "Working, plain"],
              ["Everything else", "Bot simulation, feedback loop, report, video, ...", "Yours: see pages 9–12"]],
             [0.22, 0.53, 0.25], size=9)
    pg.h("Where things are")
    pg.bullets(["GitHub: stimpy3/Lucent, branch e2v-features-gru. Setup and run commands: README.md.",
                "Every decision and number: docs/HOW_IT_WORKS.md. Data and licences: docs/DATASETS.md. Day plan "
                "and demo rules: PLAN.md (read the handover section there).",
                "The model (models/calls_e2v_s42, 1.3 MB) is not in git. It is on Hugging Face, private: "
                "huggingface.co/lucent-rebased/calls_e2v_s42 (uploaded 9 Dec). Ask to join the lucent-rebased org, "
                "run 'hf auth login', then use the download line in README.md section 3b. emotion2vec+ large "
                "(~1.2 GB) downloads itself on first run."])
    pg.done()


def p2_training(pdf):
    pg = Page(pdf, "How the model was trained", 2)
    pg.h("The idea in plain words")
    pg.bullets(["Nobody has recordings of real borrowers labelled 'distressed'. So we used public recordings of "
                "actors saying sentences in different emotions (happy, sad, angry, scared ...) and grouped those "
                "emotions into our states (page 5).",
                "A big pretrained speech model turns sound into numbers that describe HOW something is said. Our own "
                "small model (a GRU, a network with memory) learns to turn those numbers into calm / angry / "
                "distressed.",
                "Calls are not single clips, so we also built many practice calls by joining one person's "
                "clips into a storyline (e.g. calm -> angry -> distressed), and trained the GRU on those, so it "
                "follows a whole call second by second.",
                "All training audio is also passed through a fake phone line (8 kHz, phone codec, background noise), "
                "because real calls sound like that."], size=9.5)
    pg.h("We tried two 'listeners'. emotion2vec+ won")
    pg.p("Same data, same recipe, only the pretrained listener changed. WavLM (Microsoft, general speech) was "
         "first. emotion2vec+ large (trained on ~42,500 hours of emotional speech) scored higher, and it read a real "
         "laptop-mic voice correctly where WavLM called a calm person distressed for a whole minute.")
    ax = pg.axes(0.16, left=L + 0.08)
    wav, e2v = jload(ROOT / "models/gru_s42/results.json"), jload(ROOT / "models/gru_e2v_s42/results.json")
    cw, ce = jload(ROOT / "models/calls_gru_varied_s42/results.json"), jload(ROOT / "models/calls_e2v_s42/results.json")
    groups = ["Single clips, phone line\n+ some noise", "Whole practice calls,\nsecond by second"]
    a = [wav["val"]["amrnb_20"]["uar"], cw["val_calls"]["second_uar"]]
    b = [e2v["val"]["amrnb_20"]["uar"], ce["val_calls"]["second_uar"]]
    x = np.arange(2)
    bar_labels(ax, ax.bar(x - 0.18, a, 0.34, color=C["old"], label="WavLM + our GRU (old)"), "{:.2f}")
    bar_labels(ax, ax.bar(x + 0.18, b, 0.34, color=C["ours"], label="emotion2vec+ + our GRU (now)"), "{:.2f}")
    ax.set_xticks(x, groups)
    ax.set_ylim(0.33, 1.12)
    ax.axhline(1 / 3, color=C["muted"], lw=0.8, ls=":")
    ax.set_ylabel("Score (UAR)")
    ax.legend(frameon=False, loc="upper left", fontsize=9, ncol=2)
    ax.set_title("Validation score: higher is better (0.33 = guessing, 1.0 = perfect)")
    pg.p("UAR = for each state, the share of seconds the model gets right, averaged over calm, angry, distressed. "
         "Validation = people the model never trained on (not the locked test).", 8.5, color=C["muted"])
    pg.h("Training steps (scripts in scripts/)")
    pg.table(["Step", "What happens", "Script"],
             [["1. Split", "Every person goes to train, validation or test (70/15/15). Locked 6 Dec.", "make_splits.py"],
              ["2. Phone copies", "Clean clip -> 3 phone versions (codec, some noise, loud noise)", "phone_sim.py"],
              ["3. Features", "emotion2vec+ large: layers 3, 5 and last (1024 numbers each, every 0.1 s)",
               "extract_e2v.py"],
              ["4. Clip model", "GRU learns state + arousal/valence from single clips", "train_gru.py"],
              ["5. Call model", "Same GRU, trained on practice calls with random timing (calls_e2v_s42)",
               "train_calls.py"],
              ["6. Pick the threshold", "How easily it says 'distressed' (m = 0.4), chosen on practice calls, "
               "then checked on a fresh set it never saw", "run_live_calls.py"]],
             [0.18, 0.6, 0.22], size=8.8)
    pg.done()


def box(ax, x, y, w, h, text, color, size=8.6, tc="white"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.008,rounding_size=0.012", fc=color, ec="none"))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, color=tc, wrap=True)


def arrow(ax, x1, y1, x2, y2, color="#555555", text=None):
    ax.annotate("", (x2, y2), (x1, y1), arrowprops=dict(arrowstyle="-|>", color=color, lw=1.3))
    if text:
        ax.text((x1 + x2) / 2 + 0.01, (y1 + y2) / 2, text, fontsize=7.5, color=C["muted"], va="center")


def p3_pipeline(pdf):
    pg = Page(pdf, "The pipeline (what runs every second)", 3)
    ax = pg.fig.add_axes([0.04, 0.16, 0.92, 0.74])
    ax.axis("off")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    gold = "#A07D10"
    nl = chr(10)
    steps = [(f"Borrower's voice{nl}(mic or audio file)", "#6B7280"),
             (f"emotion2vec+ large{nl}(pretrained listener)", C["ours"]),
             (f"Our GRU{nl}-> calm / angry / distressed", C["ours"]),
             (f"Action ladder{nl}(how the bot should talk)", C["calm"]),
             (f"Safety latch{nl}(hand off to a human, locked)", C["distressed"]),
             ("Dashboard", "#6B7280")]
    h, gap, top = 0.1, 0.065, 0.97
    ys = [top - h - i * (h + gap) for i in range(len(steps))]
    for (text, col), y in zip(steps, ys):
        box(ax, 0.22, y, 0.5, h, text, col, 11)
    for y1, y2 in zip(ys[:-1], ys[1:]):
        arrow(ax, 0.47, y1, 0.47, y2 + h)
    ty = (ys[1] + ys[2]) / 2
    box(ax, 0.78, ty, 0.2, h, f"Sound tagger{nl}(crying, sigh,{nl}sneeze ...)", gold, 10)
    ax.plot([0.72, 0.75, 0.75], [ys[0] + h / 2, ys[0] + h / 2, ty + h / 2], color=gold, lw=1.3)
    arrow(ax, 0.75, ty + h / 2, 0.78, ty + h / 2, color=gold)
    ax.plot([0.88, 0.88], [ty, ys[4] + h / 2], color=gold, lw=1.3)
    arrow(ax, 0.88, ys[4] + h / 2, 0.72, ys[4] + h / 2, color=gold)
    ax.text(0.89, (ty + ys[4] + h / 2) / 2, f"crying{nl}(switched off{nl}for now)", fontsize=8.5, color=gold,
            va="center")
    pg.y = 0.14
    pg.p("The model (emotion2vec+ and our GRU) is done. Everything from the action ladder down is plain code the "
         "team can extend, but every action must pass through the safety latch.", 9.5, color=C["muted"])
    pg.done()


ROLE_BG = {"tvt": "#E3EBFA", "tt": "#EDE4F7", "train": "#E2F3EA", "test": "#FBE3E6", "tagger": "#FAF0D2",
           "mix": "#E9E9E9"}
ROLE_NAME = {"tvt": "Train + val + test", "tt": "Train + test", "train": "Train only", "test": "Test only",
             "tagger": "Sound tagger", "mix": "Noise for mixing"}
LOCK = "LOCKED"
DATASETS = [  # splits.csv name, shown name, language, why we added it, role, train, val, test
    ("crema-d", "CREMA-D", "English", "Largest acted set; 91 actors, 12 fixed sentences: also a same-words test",
     "tvt", "yes", "yes", LOCK),
    ("ravdess", "RAVDESS", "English", "Clean acted emotions, 24 actors, 2 fixed sentences", "tvt", "yes", "yes", LOCK),
    ("subesco", "SUBESCO", "Bengali", "Indian language; 10 fixed sentences = same-words test", "tvt", "yes", "yes",
     LOCK),
    ("maserc", "MaSERC", "Marathi", "Indian language; one sentence in every emotion = the matched-text set the "
     "brief asks for", "tvt", "yes", "yes", LOCK),
    ("hindi_kaggle", "Hindi SER (Kaggle)", "Hindi", "Hindi with clean speaker IDs, same 10 sentences", "tvt", "yes",
     "yes", LOCK),
    (None, "OMG-Emotion", "English", "Natural (not acted) YouTube speech with human energy/mood ratings", "tvt",
     "yes", "yes", LOCK),
    ("bhavvani", "BhavVani", "Hindi", "The biggest Hindi set (never play it: licence)", "tt", "yes", "-", LOCK),
    ("basis_hindi", "Basis Hindi", "Hindi", "47 extra Hindi voices recorded on phones", "train", "yes", "-", "-"),
    (None, "Svarah", "Indian English", "Calm speech from 19 states: are calm Indians wrongly flagged?", "test", "-",
     "-", LOCK + " (all)"),
    (None, "Rasa Tamil + EmoTa", "Tamil", "A language the model never trained on", "test", "-", "-",
     LOCK + " (all)"),
    (None, "Indian English (humyn-labs)", "Indian English", "Emotion and region check for Indian English", "test",
     "-", "-", LOCK + " (all)"),
    (None, "VocalSound", "-", "Sighs, coughs, sneezes, sniffs, laughs", "tagger", "-", "used 9 Dec", LOCK),
    (None, "Nonspeech7k", "-", "Crying and screaming (never play it)", "tagger", "-", "used 9 Dec", LOCK),
    (None, "MUSAN", "-", "Background noise mixed into audio for the fake phone line", "mix", "noise", "noise",
     LOCK + " (noise)"),
]


def p4_data(pdf):
    pg = Page(pdf, "The data: what each set is for", 4)
    pg.table(["Dataset", "Language", "Why we added it", "Train", "Val", "Test"],
             [[d[1], d[2], d[3], d[5], d[6], d[7]] for d in DATASETS], [0.2, 0.12, 0.42, 0.07, 0.08, 0.11],
             size=8.4, row_bg=[ROLE_BG[d[4]] for d in DATASETS],
             colors={(d[1], 5): C["bad"] for d in DATASETS if d[7].startswith(LOCK)})
    x = L
    for k, name in ROLE_NAME.items():
        pg.fig.patches.append(plt.Rectangle((x, pg.y - 0.002), 0.018, 0.011, transform=pg.fig.transFigure,
                                            color=ROLE_BG[k], ec="#999999", lw=0.5))
        pg.fig.text(x + 0.023, pg.y + 0.0035, name, fontsize=8, va="center")
        x += 0.034 + 0.0082 * len(name)
    pg.y -= 0.03
    pg.p("RED = LOCKED: the test part of every set (and the whole of the test-only sets) has never been opened. It "
         "is opened once, on 11 Dec, for the final numbers. Do not listen to, train on, tune on or look at it. "
         "A person is only ever in ONE of train / val / test, so scores are on voices the model never heard. "
         "Data and weights never go into git (licences).", 9, color=C["bad"])
    ax = pg.axes(0.15, left=L + 0.1)
    cnt = Counter()
    lang = {d[0]: d[2] for d in DATASETS if d[0]}
    for r in csv.DictReader(open(ROOT / "data/splits.csv", encoding="utf-8")):
        if r["split"] == "train" and r["state"] in ("calm", "angry", "distressed") and r["dataset"] in lang:
            cnt[(lang[r["dataset"]], r["state"])] += 1
    langs = ["English", "Hindi", "Bengali", "Marathi"]
    left = np.zeros(len(langs))
    for st in ["calm", "angry", "distressed"]:
        v = np.array([cnt[(lg, st)] for lg in langs])
        ax.barh(langs, v, left=left, color=C[st], label=st)
        left += v
    for i, t in enumerate(left):
        ax.text(t + 60, i, f"{int(t):,}", va="center", fontsize=9)
    ax.invert_yaxis()
    ax.set_xlabel("Training clips (acted datasets; OMG-Emotion not shown)")
    ax.legend(frameon=False, ncol=3, loc="lower right", fontsize=9)
    ax.set_title("Training clips by language and state (from data/splits.csv)")
    pg.done()


def p5_states(pdf):
    pg = Page(pdf, "States: what goes in, what comes out", 5)
    pg.h("Dataset emotions -> our 3 trained states")
    pg.p("No dataset is labelled 'borrower distress', so emotions stand in for it. Same grouping for every dataset.")
    pg.table(["Our state", "Made from these dataset emotions"],
             [["Calm", "neutral, calm, happy"], ["Angry", "angry"], ["Distressed", "sad, fear"],
              ["Left out", "disgust, surprise, sarcastic (no clear meaning on a collection call)"]],
             [0.25, 0.75], size=9.5, colors={("Calm", 0): C["calm"], ("Angry", 0): C["angry"],
                                             ("Distressed", 0): C["distressed"]})
    pg.h("The brief's 7 states -> our 5 (the brief allows merging if documented)")
    pg.table(["Brief's state", "Ours", "How it is decided"],
             [["Calm, cooperative", "Calm", "Trained model"],
              ["Angry", "Angry", "Trained model"],
              ["Distressed", "Distressed", "Trained model -> hands off"],
              ["Stressed, evasive", "Stressed", "Rule: energy clearly above the person's own normal, mood neutral or "
               "below, model not saying angry/distressed. No data labels 'stressed' or 'evasive'"],
              ["Resigned", "Resigned", "Rule: energy below their normal AND ≥ 4 dB quieter for 5 s. Planned to hand "
               "off like distress once tuned"]],
             [0.22, 0.15, 0.63], size=9)
    pg.h("'Their own normal' (baseline)")
    pg.p("The first 15 seconds the borrower speaks, split into three 5 s parts; the two parts that agree most are "
         "averaged, so one shout or cough in the opening cannot spoil it. Needed because some people just sound loud "
         "or quiet.")
    pg.h("Continuous outputs")
    pg.bullets(["Arousal (energy) and valence (mood), each −1 to +1, every second. Agreement on validation "
                "(CCC, 1 = perfect, phone line + some noise): arousal "
                f"{jload(ROOT / 'models/gru_e2v_s42/results.json')['val']['amrnb_20']['ccc_arousal']:.2f}, valence "
                f"{jload(ROOT / 'models/gru_e2v_s42/results.json')['val']['amrnb_20']['ccc_valence']:.2f}. Mostly "
                "measured against another AI model's scores (audEERING), not humans: say so in the report.",
                "Not built: the commitment-credibility score (0–1) for a promise to pay (page 10)."])
    pg.done()


def p6_bias(pdf):
    pg = Page(pdf, "Bias and fairness: what we found and did", 6)
    pg.p("Measured on the data and on validation results (docs/DATASETS.md section 9 has every number).", 9.5,
         color=C["muted"])
    pg.table(["Problem", "What we did", "Status"],
             [["Same person in training and test makes scores look too good",
               "Split by person; checked no identical audio in two parts", "Fixed"],
              ["Calm clips outnumber angry ones (5,823 calm vs 2,723 angry)",
               "Rare states count more in training (softer square-root weights)", "Fixed"],
              ["Timing shortcut: practice calls always turned distressed at ~20 s, so the model learned the clock",
               "Random 5–60 s openings and mixed storylines; retrained", "Fixed"],
              ["Studio audio vs phone calls", "Fake phone line on all training audio (codec + noise)",
               "Fixed (simulated)"],
              ["Few Hindi people (2 in validation)", "Added Basis (+47 Hindi voices, training only); warn in report",
               "Partly"],
              ["A few people make many clips (top 3 = 24% of training)", "Tried equal weight per person: no gain",
               "Open"],
              ["Some people's normal voice sounds 'sad'", "Compare with their own first 15 s (stressed/resigned "
               "rules); engine change helped Hindi calm", "Partly"],
              ["Acted emotion is stronger than real emotion", "Natural speech (OMG-Emotion) in training and test; "
               "live mic checks", "Partly"],
              ["Same sentences repeated: model might learn words", "Split by person; same-words (matched-text) test "
               "planned", "Open: test not run"],
              ["Gender / age / region", "Gender kept balanced where known (validation 12/12); age is not in most "
               "datasets", "Report by gender + language; age = stated gap"],
              ["Unseen language", "Tamil is test-only, never trained or tuned on", "By design"]],
             [0.38, 0.44, 0.18], size=8.6)
    pg.h("Safety by design (the brief's ethics rule)")
    pg.bullets(["The latch is a separate small module. Once it hands off, no input can make the bot push again. "
                "Checked by a fuzz test: 100,000 random calls, 31.7 million readings, all 5 rules held (9 Dec).",
                "Low confidence or bad audio never counts as calm, so the bot cannot push on uncertainty.",
                "Voice only: no transcript, no words used as signals."])
    pg.done()


def p7_results(pdf):
    pg = Page(pdf, "Results so far (validation only; locked test on 11 Dec)", 7)
    pg.p("Fresh practice calls the model never saw while choosing its settings: 288 calls, 24 validation people, "
         "run through the live pipeline exactly as in the demo. False handoff = handed to a human although the "
         "borrower was not distressed (yet). Caught = distress calls people can hear that were handed off.", 9.2)
    engines = [("WavLM + GRU\n(old)", "live_calls_v1_s2.json", 0.28, C["old"]),
               ("emotion2vec+\nas downloaded", "live_calls_e2v-large_s2.json", 0.013, C["other"]),
               ("emotion2vec+ +\nour GRU (now)", "live_calls_e2v-gru_s2.json", 0.4, C["ours"])]
    fr, ca = [], []
    for _, f, m, _ in engines:
        rows = jload(REP / f)["calls_detail"]
        a, b = score(rows, range(len(rows)), m)
        fr.append(100 * a)
        ca.append(100 * b)
    pg.y -= 0.03
    ax1 = pg.fig.add_axes([L + 0.06, pg.y - 0.24, 0.37, 0.24])
    ax2 = pg.fig.add_axes([L + 0.52, pg.y - 0.24, 0.37, 0.24])
    pg.y -= 0.24 + 0.06
    x = np.arange(3)
    bar_labels(ax1, ax1.bar(x, fr, color=[e[3] for e in engines]), "{:.1f}%")
    ax1.axhline(12.5, color=C["bad"], ls="--", lw=1)
    ax1.text(1.5, 21, "goal ≤ 12.5% (dashed line)", fontsize=8, color=C["bad"], ha="center")
    ax1.set_xticks(x, [e[0] for e in engines], fontsize=8)
    ax1.set_title("False handoffs (lower is better)")
    ax1.set_ylabel("% of calls")
    bar_labels(ax2, ax2.bar(x, ca, color=[e[3] for e in engines]), "{:.1f}%")
    ax2.axhline(95, color=C["good"], ls="--", lw=1)
    ax2.set_ylim(80, 102)
    ax2.text(-0.4, 94.0, "goal ≥ 95%", fontsize=8, color=C["good"], ha="left", va="top")
    ax2.set_xticks(x, [e[0] for e in engines], fontsize=8)
    ax2.set_title("Distress caught (higher is better)")
    pg.p("Only the current engine meets both goals on this fresh set (it was the one test that decided the engine). "
         "It is close to the line, and one 288-call set moves by a couple of points.", 9, color=C["muted"])
    ax = pg.axes(0.2, left=L + 0.08)
    cw, ce = jload(ROOT / "models/calls_gru_varied_s42/results.json"), jload(ROOT / "models/calls_e2v_s42/results.json")
    sts = ["calm", "angry", "distressed"]
    x = np.arange(3)
    bar_labels(ax, ax.bar(x - 0.18, [cw["val_calls"]["recall"][s] for s in sts], 0.34, color=C["old"],
                          label="WavLM + GRU (old)"), "{:.2f}")
    bar_labels(ax, ax.bar(x + 0.18, [ce["val_calls"]["recall"][s] for s in sts], 0.34, color=C["ours"],
                          label="emotion2vec+ + GRU (now)"), "{:.2f}")
    ax.set_xticks(x, sts)
    ax.set_ylim(0.5, 1.02)
    ax.set_ylabel("Share of seconds right")
    ax.legend(frameon=False, fontsize=8.5, loc="lower right")
    ax.set_title("Per state, second by second, on validation practice calls")
    pg.h("Honest limits")
    pg.bullets(["Acted clips joined into calls, not real collection calls. Real voices were only tried on a laptop "
                "mic (a few minutes).",
                "Hindi rests on 2 validation people; one Hindi speaker's distress reads as calm.",
                "These are validation numbers. The real, reportable numbers come from the locked test (11 Dec)."])
    pg.done()


def p8_more(pdf):
    pg = Page(pdf, "Known weak spots (measured 9 Dec)", 8)
    # long anger
    files = [("Our GRU, with memory\n(in use)", "live_calls_e2v-gru_longcheck_s0.json", C["ours"]),
             ("Retrained on\nlong anger", "live_calls_e2v_long_s42_longcheck_s0.json", C["old"]),
             ("No memory", "live_calls_e2v-clip_longcheck_s0.json", C["other"])]
    big = jload(REP / files[0][1])["calls_detail"]
    keep = big[:: max(1, len(big) // 96)][:96]
    vals = []
    for name, f, _ in files:
        rows = jload(REP / f)["calls_detail"]
        rows = keep if len(rows) > 96 else rows
        vals.append(100 * score(rows, range(len(rows)), 0.4)[0])
    ax = pg.axes(0.15, left=L + 0.08, right=0.6)
    bar_labels(ax, ax.bar(range(3), vals, color=[f[2] for f in files]), "{:.1f}%")
    ax.set_xticks(range(3), [f[0] for f in files], fontsize=8.5)
    ax.set_ylabel("False handoffs, % of calls")
    ax.set_title("1. Long anger (1–2 min angry, then calm; no distress)")
    pg.fig.text(0.64, pg.y + 0.195, "\n".join(textwrap.wrap(
        "After a long angry stretch the model starts calling it 'distressed' and hands off in about 1 call in 4. "
        "Memory is not the cause (without memory it is twice as bad), and retraining on long anger did not help. "
        "Planned fix (not built): hand off on purpose when anger keeps going after the bot offered restructuring, "
        "with its own reason on screen.", 42)), fontsize=8.8, va="top")
    # non-speech
    B = jload(REP / "nonspeech_check.json")["B_our_model"]
    names = ["CONTROL_calm_speech", "cough", "throatclearing", "laughter", "sneeze", "sigh", "sniff"]
    show = ["calm speech", "cough", "throat clear", "laugh", "sneeze", "sigh", "sniff"]
    v = [B[n]["pct_with_angry_or_distressed_reading"] for n in names]
    ax = pg.axes(0.15, left=L + 0.08, right=0.6)
    cols = [C["calm"]] + [C["bad"] if x >= v[0] + 10 else C["other"] for x in v[1:]]
    bar_labels(ax, ax.bar(range(len(v)), v, color=cols), "{:.0f}%")
    ax.set_xticks(range(len(v)), show, fontsize=8.5, rotation=20)
    ax.set_ylabel("% of calls with an angry/\ndistressed reading")
    ax.set_title("2. Non-speech sounds inside a calm call")
    pg.fig.text(0.64, pg.y + 0.195, "\n".join(textwrap.wrap(
        "Sneezes, sniffs and sighs often get read as ANGRY (red = clearly above calm speech). Coughs and throat "
        "clears are fine. The fix is built but switched off: skip seconds the sound tagger marks as sneeze/sniff, "
        "like silence. It needs its cut-off set on phone-quality calls first (PLAN.md handover).", 42)),
        fontsize=8.8, va="top")
    # tagger
    A = jload(REP / "nonspeech_check.json")["A_tagger"]
    snd = ["crying", "screaming", "sigh", "cough", "sneeze", "sniff"]
    v = [100 * A[s]["hit_at_that_cut"] for s in snd]
    ax = pg.axes(0.13, left=L + 0.08, right=0.6)
    bar_labels(ax, ax.bar(range(len(v)), v, color=C["warn"]), "{:.0f}%")
    ax.set_xticks(range(len(v)), snd, fontsize=8.5)
    ax.set_ylim(0, 110)
    ax.set_ylabel("% caught")
    ax.set_title("3. Sound tagger, caught at ≤ 1% false alarms on calm speech")
    pg.fig.text(0.64, pg.y + 0.175, "\n".join(textwrap.wrap(
        "Validation clips, clean audio; cut-offs picked on the same clips, so optimistic. Not yet checked on phone "
        "audio. Crying is the one that matters: a red flag that hands off.", 42)), fontsize=8.8, va="top")
    # speed
    gpu = jload(REP / "live_calls_e2v-gru_s2.json")["ms_per_update_median"]
    cpu = jload(REP / "live_calls_e2v-gru_s9.json")["ms_per_update_median"]
    ax = pg.axes(0.07, left=L + 0.08, right=0.6)
    ax.barh(["GPU", "Laptop CPU"], [gpu, cpu], color=[C["ours"], C["bad"]])
    ax.axvline(500, color=C["ink"], ls="--", lw=1)
    ax.text(505, 1.35, "brief: < 500 ms", fontsize=8)
    for i, t in enumerate([gpu, cpu]):
        ax.text(t + 10, i, f"{t:.0f} ms", va="center", fontsize=9)
    ax.set_xlim(0, 850)
    ax.set_title("4. Time per update (median)")
    pg.fig.text(0.64, pg.y + 0.115, "\n".join(textwrap.wrap(
        "Too slow on CPU. The big emotion2vec+ listener is the cost. First thing to try: int8 compression "
        "(no retraining), then check the readings still match. The tagger adds ~95 ms on CPU.", 42)),
        fontsize=8.8, va="top")
    pg.done()


def p9_rules(pdf):
    pg = Page(pdf, "Your part: what to do, and what not to touch", 9)
    pg.p("You are free to build your own ideas and differentiators on top of Lucent: new features, a better "
         "dashboard, a bot, anything that makes the demo stronger. The ONLY limits are the 'do not touch' list "
         "below.", 10.5, bold=True, color=C["calm"], width=82)
    pg.h("Do not touch (the only rules)")
    pg.table(["Thing", "Why"],
             [["The locked test set (test rows in data/splits.csv, data/splits.csv itself)",
               "Opened once, on 11 Dec, for the final numbers. Looking at it earlier makes every result unfair"],
              ["The model and its threshold (models/calls_e2v_s42, m = 0.4)", "Chosen by a fixed rule on fresh calls; "
               "changing them means redoing the tests"],
              ["lucent/latch.py (safety latch)", "Only with pytest tests passing and the fuzz test re-run"],
              ["Data, recordings, model weights in git", "Licences forbid sharing; .gitignore keeps them out"],
              ["Playing BhavVani, OMG-Emotion, Nonspeech7k or EmoTa audio", "Licences. Demo audio: CC BY sets "
               "(MaSERC, SUBESCO, Svarah, Indian English) with credit, PLAN.md part 2"],
              ["Real people's names / data", "Speaker codes only; DPDP Act"]],
             [0.45, 0.55], size=8.8)
    pg.h("How to work")
    pg.bullets(["Build ON TOP of the model's output: every second you get state + confidence + arousal + valence + "
                "the latch's decision (lucent/pipeline.py, Call.feed returns one record per second). You do not need "
                "to understand the model inside.",
                "Every new action goes through the latch (guard.step). Never add a path around it.",
                "Your own branch -> pull request. Decisions and results go into the 4 docs (HOW_IT_WORKS, DATASETS, "
                "JUDGE_QA, PLAN), no new doc files.",
                "Label guesses as guesses. Measure before claiming. Judges weigh honest limits."])
    pg.h("Run it")
    pg.p("python -I scripts/lucent_demo.py --mic --engine e2v-gru --m 0.4 --tags --pushy-bot", 9.5, bold=True)
    pg.p("First get the model: README.md section 3b (download from huggingface.co/lucent-rebased/calls_e2v_s42). "
         "Then open http://localhost:8765. --file call.wav plays a file instead of the mic.", 9.5)
    pg.h("Should we build a bot to simulate the call? Yes")
    pg.p("The brief is 'Agentic AI' and the demo must show actions changing live. Today the 'bot' is one fixed "
         "request ('push for payment'). A simulated collector bot makes the loop visible:")
    pg.bullets(["Collector bot side: a script (or an LLM) that 'says' the next line: greeting, reminder, payment "
                "ask, restructuring offer. It asks Lucent each second what it is ALLOWED to do, and changes its "
                "next line to match (slow down -> softer line; restructuring -> plan offer; handoff -> 'connecting "
                "you to a colleague').",
                "Borrower side: play prepared audio (allowed datasets, or the team's own consented role-plays). "
                "Optional: text-to-speech for the bot's lines so the call sounds like a call.",
                "This is perceive -> reason -> decide -> act, end to end, and it is what judges will see."])
    pg.done()


def p10_brief(pdf):
    pg = Page(pdf, "Brief items still open", 10)
    pg.p("From the official brief (docs/Perfios_Problem_Statement.pdf). Finals score: live demo 25%, results on "
         "every metric 30%, rigour 15%, responsible design 15%, presentation 15%.", 9.5, color=C["muted"])
    rows = [["Must", "Content-invariance test: same sentence, different emotions (matched text), compared with a "
             "TEXT-ONLY model on the same clips", "Not done. Branch text-only-baseline exists (empty). Sets: CREMA-D, "
             "MaSERC, SUBESCO"],
            ["Must", "Matched-text pair played in the live demo", "Not done (MaSERC/SUBESCO clip pair)"],
            ["Must", "Ethics + fairness note in the demo: how distress -> handoff is enforced in code",
             "Latch + fuzz test exist; the note/slide is not written"],
            ["Must", "CCC (arousal, valence) + UAR on the held-out test set; distress recall at a stated "
             "false-alarm rate; fairness by gender, age band, language", "Locked test on 11 Dec (Sohan)"],
            ["Must", "Under 500 ms per update on a laptop CPU", "702 ms: open (try int8)"],
            ["Done", "Arousal/valence track over time + a state per turn on screen", "Already on the current "
             "dashboard (page 12): affect track, distress chart, state per turn"],
            ["Must", "Commitment-credibility score (0–1) on any promise to pay", "Not built"],
            ["Must", "Adversarial de-biasing (named in the brief)", "Dropped: say so and why in the report"],
            ["Must", "Whisper-style encoders tested for word leakage", "We use no speech-recognition encoder: state it"],
            ["Must", "README: setup, run the demo, reproduce every number", "Partly (setup + demo yes)"],
            ["Must", "Report ≤ 6 pages; results table, one row per metric, 'not attempted' where so; 3-min video",
             "Not started"],
            ["Stretch", "Collector-side conduct monitor (agent frustration, aggression, tone breaches)",
             "Not built"],
            ["Stretch", "Credibility score vs a transcript-only baseline on promise-to-pay outcomes", "Not built"],
            ["Done", "Stretch goal: more than one Indian language", "Already done: Hindi, Bengali and Marathi "
             "in training, Tamil as an unseen test language. Say so in the report"]]
    pg.table(["", "What the brief asks", "Where we are"], rows, [0.09, 0.53, 0.38], size=8.5,
             colors={("Must", 0): C["bad"], ("Stretch", 0): C["warn"], ("Done", 0): C["good"]})
    pg.done()


def p11_ideas(pdf):
    pg = Page(pdf, "Ideas beyond the model (the model is just the brain)", 11)
    pg.p("These are only examples. Add your own ideas freely; just keep to the 'do not touch' list on page 9.",
         10, bold=True, color=C["calm"], width=86)
    pg.table(["Idea", "What it is", "Why judges care"],
             [["Feedback loop", "After 'slow down', check whether stress actually drops in the next ~20 s; if not, "
               "step up (restructuring, then human)", "Real agent behaviour: acts, observes, adapts"],
              ["Simulated collector bot", "Bot lines that change with Lucent's allowed actions (page 9)",
               "Makes the agentic loop visible"],
              ["Handoff note for the human", "When handing off: a short card: time, what was heard, which seconds, "
               "what the bot had said, suggested opening line", "Human agent starts informed; good for demo"],
              ["'Why' for every alert", "Plain reason: 'voice got quieter and flatter than her first 15 s'",
               "Explainability (responsible design 15%)"],
              ["Promise-to-pay credibility", "When the borrower says they'll pay ('haan ji'), score it from voice "
               "state at that moment (calm vs resigned); a resigned 'yes' is not a real promise", "Named in the brief"],
              ["Collector tone monitor", "Run the same model on the collector's channel: flag aggression",
               "Brief stretch goal; Fair Practices Code"],
              ["Supervisor view", "Many calls at once, sorted by risk; handoffs on top", "Shows it scales"],
              ["Privacy switches", "No audio stored by default; DPDP consent notice at call start",
               "DPDP Act is in the brief"]],
             [0.2, 0.5, 0.3], size=8.6)
    pg.h("A better dashboard: some ideas")
    pg.bullets(["The current dashboard (page 12) is a first, tentative version built for testing. Building a better "
                "one is yours.",
                "Ideas: a bot timeline (what the bot said, what Lucent allowed); the handoff note card; markers on "
                "the track for sounds heard (crying, sigh); a 'why' line in plain words for every alert; a matched-"
                "text pair view (same sentence, two emotions, two tracks side by side) for the demo; a supervisor "
                "view of many calls."])
    pg.done()


def p12_dashboard(pdf):
    pg = Page(pdf, "The current dashboard (real screenshot, 9 Dec)", 12)
    pg.p("This is what runs today (scripts/lucent_demo.py, README 3b). It is tentative: built for testing the "
         "model, not for the judges. Improve it or replace it as you like; keep the safety latch in the path.",
         10, bold=True, color=C["calm"], width=86)
    img = plt.imread(REP / "figures" / "dashboard_9dec.png")
    h_img = (R - L) * W * img.shape[0] / img.shape[1] / H
    ax = pg.fig.add_axes([L, pg.y - h_img, R - L, h_img])
    ax.imshow(img)
    ax.axis("off")
    pg.y -= h_img + 0.015
    pg.p("What it shows: a 64 s made-up call of SUBESCO validation clips (one speaker: calm, then angry, then "
         "distressed), with the 'pushy bot' switched on. The latch handed off at 46 s; after that every other action "
         "is greyed out. Left: state now, the brief's 5 states, allowed bot actions, speed. Right: energy/mood track, "
         "calm/angry/distressed track, state per turn, how the handoff is enforced. The 'sneeze' tag on distressed "
         "speech is a wrong tag: the tagger is display-only and not tuned for phone audio yet.", 8.8, width=108)
    pg.done()


def main():
    with PdfPages(OUT) as pdf:
        for f in [p1_cover, p2_training, p3_pipeline, p4_data, p5_states, p6_bias, p7_results, p8_more, p9_rules,
                  p10_brief, p11_ideas, p12_dashboard]:
            f(pdf)
    print(OUT)


if __name__ == "__main__":
    main()
