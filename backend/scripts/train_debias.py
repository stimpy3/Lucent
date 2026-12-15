"""Adversarial de-biasing (14 Dec, overnight). An extra experiment: the demo model is NOT changed.

Settings fixed before running:
  - same training as calls_e2v_s42 (same start model, calls, loss, batch, learning rate, patience)
  - plus a small "adversary" that tries to name the sentence of each clip from the GRU's hidden state;
    its gradient is reversed (lambda 0.5, ramped over rounds 1-5), so the GRU is pushed to forget words.
    Sentences are told apart inside one dataset only (CREMA-D, RAVDESS, Kaggle Hindi, SUBESCO), so the
    penalty is about words, not about which dataset or language it is.
  - best round = highest validation per-second UAR from round 6 on (full penalty)
  - 3 seeds (42, 43, 44). The one reported is chosen on VALIDATION only: lowest word-probe sentence
    accuracy among seeds within 0.02 UAR of the current model; if none, the highest UAR.
  - only that chosen seed is then run on the test clips and test calls, once. Test run after the locked test.

    python -I scripts/train_debias.py            # wait for other jobs, train, pick, test, upload
    python -I scripts/train_debias.py trial      # tiny run of every step, no waiting, no upload
"""
import csv
import json
import os
import random
import sys
import time
from pathlib import Path

os.environ["LUCENT_FEATS"] = "e2v_large"
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import numpy as np  # noqa: E402
import torch  # noqa: E402
import torch.nn.functional as F  # noqa: E402

import ckpt  # noqa: E402
import train_calls as tc  # noqa: E402
from lucent.simcalls import STATES, build_pools, feat_path, fixed_calls, make_call  # noqa: E402

TRIAL = "trial" in sys.argv
OUT = ROOT / "results"
MODELS = ROOT.parent / "models"
DATA = ROOT.parent / "data"
LAMBDA, RAMP = 0.5, 5
SENTENCE = {"crema-d": lambda n: n.split("_")[1], "ravdess": lambda n: n.split("-")[4],
            "subesco": lambda n: __import__("re").search(r"_S_(\d+)_", n).group(1),
            "hindi_kaggle": lambda n: __import__("re").search(r"-(\d+)\.wav$", n).group(1)}
DS_OF = {}
SENT_IDS = {}            # (dataset, sentence) -> class
GROUPS = {}              # dataset -> list of its classes


def say(*a):
    print(time.strftime("%H:%M"), *a, flush=True)


def build_sentence_ids():
    for r in csv.DictReader(open(DATA / "splits.csv", encoding="utf-8")):
        d = r["dataset"]
        if d in SENTENCE and r["split"] == "train":
            key = (d, SENTENCE[d](Path(r["path"]).name))
            if key not in SENT_IDS:
                SENT_IDS[key] = len(SENT_IDS)
                GROUPS.setdefault(d, []).append(SENT_IDS[key])
        DS_OF[r["path"]] = d


class Reverse(torch.autograd.Function):
    @staticmethod
    def forward(ctx, x, lam):
        ctx.lam = lam
        return x.view_as(x)

    @staticmethod
    def backward(ctx, g):
        return -ctx.lam * g, None


class Calls(torch.utils.data.Dataset):
    def __init__(self, calls, av):
        self.calls, self.av = calls, av

    def __len__(self):
        return len(self.calls)

    def __getitem__(self, i):
        for attempt in range(60):       # computer out of memory (15 Dec): wait for some to free up, don't crash
            try:
                return self._load(i)
            except MemoryError:
                say("low memory, waiting 30 s")
                time.sleep(30)
        return self._load(i)

    def _load(self, i):
        c = self.calls[i]
        xs, ys, avs, spans, t = [], [], [], [], 0
        for p, state, v in c["clips"]:
            x = np.load(feat_path(v, p)).astype(np.float16)
            d = DS_OF.get(p)
            if d in SENTENCE:
                k = SENT_IDS.get((d, SENTENCE[d](Path(p).name)))
                if k is not None:
                    spans.append((t, t + len(x), k, d))
            t += len(x)
            xs.append(x)
            ys.append(np.full(len(x), STATES.index(state)))
            avs.append(np.tile(np.array(self.av.get(p, (np.nan, np.nan)), np.float32), (len(x), 1)))
        return (torch.from_numpy(np.concatenate(xs)), torch.from_numpy(np.concatenate(ys)),
                torch.from_numpy(np.concatenate(avs)), spans)


def collate(b):
    x, y, a = tc.collate([t[:3] for t in b])
    return x, y, a, [t[3] for t in b]


# 15 Dec, set before any test result: everything must be done by 08:00, so no new seed starts after
# NEW_SEED_BY and no seed trains past TRAIN_END. The test then has about an hour.
NEW_SEED_BY, TRAIN_END = "05:45", "06:45"


def late(hhmm):
    return not TRIAL and hhmm <= time.strftime("%H:%M") < "12:00"


def train(seed, val):
    random.seed(seed), np.random.seed(seed), torch.manual_seed(seed)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    name = f"calls_e2v_debias_s{seed}" + ("_trial" if TRIAL else "")
    out = MODELS / name
    out.mkdir(parents=True, exist_ok=True)
    model = tc.Net("gru", 128).to(dev)
    model.load_state_dict(torch.load(MODELS / "gru_e2v_s42" / "best.pt", map_location=dev))
    adv = torch.nn.Sequential(torch.nn.Linear(128, 128), torch.nn.ReLU(), torch.nn.Linear(128, len(SENT_IDS))).to(dev)
    pools, av = build_pools("train"), tc.av_lookup()
    spks = sorted(pools)
    rng = random.Random(f"train-calls-{seed}")
    opt = torch.optim.AdamW([{"params": model.parameters()}, {"params": adv.parameters(), "lr": 2e-3}],
                            lr=5e-4, weight_decay=1e-2)
    epochs, per_epoch, patience, first_ok = (int(os.environ.get("TRIAL_EPOCHS", 1)), 32, 10, 1) if TRIAL else (30, 2000, 10, RAMP + 1)
    json.dump({"name": name, "cell": "gru", "feats": "e2v_large", "seed": seed, "norm_k": 0, "timing": "varied",
               "debias": {"lambda": LAMBDA, "ramp_rounds": RAMP, "sentences": len(SENT_IDS)}},
              open(out / "config.json", "w"), indent=2)
    best, best_ep, cw, counts, t0 = -1, 0, None, np.zeros(len(STATES)), time.time()
    state, start_ep, stop = out / "ckpt.pt", 1, False
    if state.exists():
        ck = torch.load(state, map_location="cpu", weights_only=False)
        model.load_state_dict(ck["model"]), adv.load_state_dict(ck["adv"]), opt.load_state_dict(ck["opt"])
        best, best_ep, cw, counts, stop = ck["best"], ck["best_ep"], ck["cw"].to(dev), ck["counts"], ck["stop"]
        rng.setstate(ck["rng"]), random.setstate(ck["py"]), np.random.set_state(ck["np"])
        torch.set_rng_state(ck["torch"])
        if ck["cuda"] is not None and dev == "cuda":
            torch.cuda.set_rng_state(ck["cuda"])
        start_ep = ck["ep"] + 1
        say(f"seed {seed}: resuming after round {ck['ep']}")
    log = open(out / "log.csv", "a" if state.exists() else "w", newline="")
    lw = csv.writer(log)
    if start_ep == 1:
        lw.writerow(["epoch", "loss", "adv_loss", "second_uar", "latch_caught", "latch_false", "minutes"])
    for ep in range(start_ep, (start_ep if stop else epochs + 1)):
        calls = [make_call(rng, s, pools[s], timing="varied") for s in (rng.choice(spks) for _ in range(per_epoch))]
        if cw is None:
            for c in calls[:500]:
                for _, st, _ in c["clips"]:
                    counts[STATES.index(st)] += 1
            cw = torch.tensor(counts.max() / np.maximum(counts, 1), dtype=torch.float32, device=dev)
        lam = LAMBDA * min(1.0, ep / RAMP)
        dl = torch.utils.data.DataLoader(Calls(calls, av), batch_size=16, shuffle=True, collate_fn=collate)
        model.train(), adv.train()
        tot = atot = nb = 0
        for x, y, av_t, spans in dl:
            x, y, av_t = x.to(dev).float(), y.to(dev), av_t.to(dev)
            mixed = (x * torch.softmax(model.lw, 0)[None, None, :, None]).sum(2)
            h, _ = model.rnn(model.inp(mixed))
            hd = model.drop(h)
            lo, pav = model.state(hd), torch.sigmoid(model.av(hd))
            loss = F.cross_entropy(lo.reshape(-1, len(STATES)), y.reshape(-1), weight=cw, ignore_index=-1)
            ok = ~torch.isnan(av_t[..., 0])
            if ok.sum() > 2:
                loss = loss + (2 - tc.ccc(pav[..., 0][ok], av_t[..., 0][ok]) - tc.ccc(pav[..., 1][ok], av_t[..., 1][ok]))
            pooled, gold, ds = [], [], []
            for b, sp in enumerate(spans):
                for s, e, k, d in sp:
                    pooled.append(h[b, s:e].mean(0))
                    gold.append(k)
                    ds.append(d)
            a_loss = torch.zeros((), device=dev)
            if pooled:
                logits = adv(Reverse.apply(torch.stack(pooled), lam))
                mask = torch.full_like(logits, float("-inf"))
                for i, d in enumerate(ds):
                    mask[i, GROUPS[d]] = 0
                a_loss = F.cross_entropy(logits + mask, torch.tensor(gold, device=dev))
                loss = loss + a_loss
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            tot += loss.item()
            atot += a_loss.item()
            nb += 1
        res = tc.score(model, val, "stream", dev)
        lw.writerow([ep, round(tot / nb, 4), round(atot / nb, 4), round(res["second_uar"], 4),
                     round(res["latch_caught"], 3), res["latch_false_calls"], round((time.time() - t0) / 60, 1)])
        log.flush()
        say(f"seed {seed} round {ep}: loss {tot / nb:.3f} adv {atot / nb:.3f} val UAR {res['second_uar']:.3f}")
        if ep >= first_ok and res["second_uar"] > best:
            best, best_ep = res["second_uar"], ep
            torch.save(model.state_dict(), out / "best.pt")
            json.dump({"mode": "stream", "best_epoch": ep, "val_calls": res}, open(out / "results.json", "w"), indent=2)
        stop = bool(best_ep) and ep - best_ep >= patience
        torch.save({"ep": ep, "model": model.state_dict(), "adv": adv.state_dict(), "opt": opt.state_dict(),
                    "best": best, "best_ep": best_ep, "cw": cw.cpu(), "counts": counts, "stop": stop,
                    "rng": rng.getstate(), "py": random.getstate(), "np": np.random.get_state(),
                    "torch": torch.get_rng_state(),
                    "cuda": torch.cuda.get_rng_state() if dev == "cuda" else None}, out / "ckpt.tmp")
        os.replace(out / "ckpt.tmp", state)
        if stop or (best_ep and late(TRAIN_END)):
            say(f"seed {seed}: stopped after round {ep}")
            break
    return name, best


def probe(model_name):
    """Word probe on CREMA-D: train actors -> validation actors (same as scripts/word_probe.py)."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from word_probe import readings
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    model = tc.load_call_model(MODELS / model_name, dev).eval()
    data = {"train": ([], []), "val": ([], [])}
    rows = [r for r in csv.DictReader(open(DATA / "splits.csv", encoding="utf-8"))
            if r["dataset"] == "crema-d" and r["split"] in data and r["state"] in STATES]
    with torch.no_grad():
        for r in rows[::40] if TRIAL else rows:
            f = DATA / "feats" / "e2v_large" / "clean" / Path(r["path"]).with_suffix(".npy")
            if f.exists():
                data[r["split"]][0].append(readings(model, np.load(f), dev)[1])
                data[r["split"]][1].append(Path(r["path"]).name.split("_")[1])
    clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000))
    clf.fit(np.stack(data["train"][0]), data["train"][1])
    return float((clf.predict(np.stack(data["val"][0])) == np.array(data["val"][1])).mean())


def test_run(model_name):
    """The chosen model on the same test clips and calls as the locked test. Writes results/debias_test.json."""
    import evaluate as ev
    import test_final as tf
    from lucent.metrics import ccc, uar
    from lucent.pipeline import SR, Call, make_cry_addon, make_detector
    from lucent.tagger import SoundTagger
    from lucent.testcalls import test_calls
    det = make_detector("e2v-gru", model_name)
    tagger = SoundTagger(device=det.dev)
    cry = make_cry_addon(det, tagger)
    ours = json.load(open(OUT / "final_clips.json", encoding="utf-8"))
    orig_calls = json.load(open(OUT / "final_calls.json", encoding="utf-8"))
    every = [c for k in (2, 3, 4) for c in test_calls(k, 12, 0)]
    if TRIAL:
        ours, every = ours[:20], every[:2]
    res = {"label": "run after the locked test (14-15 Dec); model chosen on validation", "model": model_name}

    def clip_uar(rows, f):
        r = [x for x in rows if f in x]
        g = np.array([STATES.index(x["state"]) for x in r])
        return uar(g, np.array([np.argmax(x[f]["p"]) for x in r]))

    def call_scores(calls):
        sec = [s for c in calls for s in c["seconds"]]
        gold, pred = np.array([s[0] for s in sec]), np.array([s[1] for s in sec])
        aud = [c for c in calls if c["audible"] and not c["false"]]
        av = [ccc(*zip(*[(s[i], s[i + 2]) for s in sec if s[i] is not None and s[i + 2] is not None])) for i in (2, 3)]
        return {"calls": len(calls), "uar": uar(gold, pred), "wrong_handoffs": sum(c["false"] for c in calls),
                "caught": sum(c["handoff_s"] is not None for c in aud), "audible": len(aud),
                "ccc_arousal": av[0], "ccc_valence": av[1]}

    tag = "debias" + ("_trial" if TRIAL else "")
    rows = ckpt.load(f"{tag}_clips_{model_name}", [])
    for i, r in enumerate(ours):
        if i < len(rows):
            continue
        x = ev._load(tf.DATA / r["path"]).astype(np.float32)
        x = np.concatenate([x, np.zeros((-len(x)) % SR, np.float32)])
        row = {k: r[k] for k in ("path", "state")}
        for name, ph in (("on", True), ("off", False)):
            sp = [s for s in Call(det, phone=ph).feed(x) if s["speech"]]
            if sp:
                row[name] = {"p": det.scaled(np.mean([s["p"] for s in sp], 0)).tolist()}
        rows.append(row)
        if len(rows) % 100 == 0 or len(rows) == len(ours):
            ckpt.save(f"{tag}_clips_{model_name}", rows)
        if i % 500 == 0:
            say("test clip", i, "/", len(ours))
    for name, ph in (("off", False), ("on", True)):
        out = ckpt.load(f"{tag}_calls_{name}_{model_name}", [])
        for c in every[len(out):]:
            out.append(tf.one_call(det, tagger, cry, c, ph)[0])
            if len(out) % 10 == 0 or len(out) == len(every):
                ckpt.save(f"{tag}_calls_{name}_{model_name}", out)
        res[f"filter_{name}"] = {"clip_uar": clip_uar(rows, name), "current_model_clip_uar": clip_uar(ours, name),
                                 "calls": call_scores(out), "current_model_calls": call_scores(orig_calls[name]["calls"])}
        (OUT / ("debias_test_trial.json" if TRIAL else "debias_test.json")).write_text(json.dumps(res, indent=2))
        say("RESULT test filter", name, json.dumps(res[f"filter_{name}"]))


def upload(model_name):
    from huggingface_hub import HfApi, hf_hub_download
    api, repo = HfApi(), f"lucent-rebased/{model_name}"
    api.create_repo(repo, private=True, exist_ok=True)
    (MODELS / model_name / "README.md").write_text(
        "Lucent: experimental de-biased call GRU (emotion2vec+ large features). NOT the demo model; the demo "
        "uses calls_e2v_s42. See config.json and results.json.\n", encoding="utf-8")
    api.upload_folder(repo_id=repo, folder_path=str(MODELS / model_name),
                      allow_patterns=["best.pt", "config.json", "results.json", "log.csv", "README.md"])
    api.upload_file(repo_id=repo, path_in_repo="LICENSE",
                    path_or_fileobj=hf_hub_download("lucent-rebased/calls_e2v_s42", "LICENSE"))
    say("uploaded (private):", repo)


def wait_for_other_jobs():
    """One GPU job at a time: start only when no earlier test job is running (two checks, 90 s apart)."""
    import subprocess
    query = ("@(Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -match "
             "'baseline_test|test_omg_svarah|hindi_val_calls' }).Count")
    clear = 0
    while clear < 2:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", query], capture_output=True, text=True)
        clear = clear + 1 if r.stdout.strip() == "0" else 0
        time.sleep(90)


def main():
    if not TRIAL:
        say("waiting for the earlier jobs")
        wait_for_other_jobs()
    build_sentence_ids()
    say("sentences:", len(SENT_IDS))
    val = fixed_calls("val", 5 if TRIAL else 12, timing="varied")
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    base = {"val_uar": tc.score(tc.load_call_model(MODELS / "calls_e2v_s42", dev), val, "stream", dev)["second_uar"],
            "probe_sentence": probe("calls_e2v_s42")}
    say("current model on validation:", base)
    seeds = ckpt.load("debias_seeds" + ("_trial" if TRIAL else ""), {})
    for seed in (42,) if TRIAL else (42, 43, 44):
        if any(n.startswith(f"calls_e2v_debias_s{seed}") for n in seeds):
            continue
        if seeds and late(NEW_SEED_BY) and not (MODELS / f"calls_e2v_debias_s{seed}" / "ckpt.pt").exists():
            say(f"seed {seed} not started: not enough time left")
            continue
        name, best = train(seed, val)
        seeds[name] = {"val_uar": best, "probe_sentence": probe(name)}
        say(name, seeds[name])
        ckpt.save("debias_seeds" + ("_trial" if TRIAL else ""), seeds)
    good = {n: v for n, v in seeds.items() if v["val_uar"] >= base["val_uar"] - 0.02}
    chosen = (min(good, key=lambda n: good[n]["probe_sentence"]) if good
              else max(seeds, key=lambda n: seeds[n]["val_uar"]))
    name = "debias_val_trial.json" if TRIAL else "debias_val.json"
    (OUT / name).write_text(json.dumps({"current": base, "seeds": seeds, "chosen": chosen}, indent=2))
    say("chosen on validation:", chosen)
    if not TRIAL:
        try:
            upload(chosen)
        except Exception as e:  # noqa: BLE001
            say("upload failed:", repr(e))
    test_run(chosen)
    say("done")


if __name__ == "__main__":
    main()
