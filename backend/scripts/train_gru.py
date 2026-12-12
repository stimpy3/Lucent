"""Train the state + energy/mood model on saved WavLM features (Days 4-5).

Model: learned mix of WavLM layers 4/8/12 -> small projection -> GRU (or LSTM, or no memory)
-> two outputs: state (calm / angry / distressed) and energy+mood (arousal, valence, 0..1).
Stressed and resigned are rules on top (docs/ARCHITECTURE.md), not trained here.

Decisions (docs/MODEL.md):
- 3 s windows (30 steps of 0.1 s); each window takes its clip's label.
- Class weights by inverse frequency: biggest class / this class.
- Energy/mood answers: audEERING scores (clean audio), except OMG-Emotion, which uses its human
  ratings (valence -1..1 mapped to 0..1). OMG clips have no state label, so they train only this part.
- Training sees the clean clip or one of its 2 phone copies, picked at random each time.
- Best round is picked on VALIDATION only (mean UAR over the 3 phone conditions). The test set is
  never loaded here.

    python -I scripts/train_gru.py --name gru_s42                 # GRU, seed 42
    python -I scripts/train_gru.py --cell lstm --name lstm_s42    # comparison
    python -I scripts/train_gru.py --cell none --name nomem_s42   # no-memory baseline
Output (git-ignored): models/<name>/best.pt, log.csv, results.json, config.json
"""
import argparse
import os
import csv
import json
import math
import random
import time
from collections import Counter
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
# Which features the model listens through (9 Dec): LUCENT_FEATS=wavlm (default, v1) or e2v_large
# (emotion2vec+ large, scripts/extract_e2v.py). Same layout: (steps of 0.1 s, 3 layers, FEAT_DIM).
FEAT_NAME = os.environ.get("LUCENT_FEATS", "wavlm")
FEAT_DIMS = {"wavlm": 768, "e2v_large": 1024, "e2v_large_live": 1024}   # _live: extract_e2v.py --live
FEAT_DIM = FEAT_DIMS[FEAT_NAME]
FEATS = DATA / "feats" / FEAT_NAME
STATES = ["calm", "angry", "distressed"]
SKIP = {"svarah", "vocalsound", "nonspeech7k", "musan"}
TRAIN_VERSIONS = ["clean", "train1", "train2"]
EVAL_VERSIONS = ["amrnb_clean", "amrnb_20", "amrnb_10", "clean"]
SELECT_ON = ["amrnb_clean", "amrnb_20", "amrnb_10"]
WIN, HOP = 30, 10  # 3 s windows, 1 s apart (steps of 0.1 s)


def feat_path(version, path):
    return FEATS / version / Path(path).with_suffix(".npy")


def load_items(splits):
    aud = {r["path"]: (float(r["arousal"]), float(r["valence"]))
           for r in csv.DictReader(open(DATA / "feats" / "audeering.csv", encoding="utf-8"))}
    omg = {}
    for r in csv.DictReader(open(DATA / "omg_audio" / "labels.csv", encoding="utf-8")):
        p = "omg_audio/" + r["path"].replace("\\", "/")
        omg[p] = (float(r["arousal"]), (float(r["valence"]) + 1) / 2)
    items = []
    for r in csv.DictReader(open(DATA / os.environ.get("LUCENT_SPLITS", "splits.csv"), encoding="utf-8")):
        if r["dataset"] in SKIP or r["split"] not in splits:
            continue
        if not feat_path("clean", r["path"]).exists():  # empty audio (19 OMG clips)
            continue
        state = STATES.index(r["state"]) if r["state"] in STATES else -1
        av = omg.get(r["path"]) if r["dataset"] == "omg" else aud.get(r["path"])
        if state < 0 and av is None:
            continue
        items.append({"path": r["path"], "split": r["split"], "dataset": r["dataset"], "speaker": r["speaker"],
                      "state": state, "av": av if av is not None else (math.nan, math.nan)})
    return items


class TrainSet(torch.utils.data.Dataset):
    def __init__(self, items):
        self.items = items

    def __len__(self):
        return len(self.items)

    def __getitem__(self, i):
        it = self.items[i]
        vs = [v for v in TRAIN_VERSIONS if feat_path(v, it["path"]).exists()]
        x = np.load(feat_path(random.choice(vs), it["path"]))
        if len(x) > WIN:
            s = random.randint(0, len(x) - WIN)
            x = x[s:s + WIN]
        return torch.from_numpy(x.astype(np.float32)), it["state"], torch.tensor(it["av"], dtype=torch.float32)


def pad(xs):
    T = max(len(x) for x in xs)
    out = torch.zeros(len(xs), T, *xs[0].shape[1:])
    mask = torch.zeros(len(xs), T, dtype=torch.bool)
    for i, x in enumerate(xs):
        out[i, :len(x)] = x
        mask[i, :len(x)] = True
    return out, mask


def collate_train(b):
    x, mask = pad([t[0] for t in b])
    return x, mask, torch.tensor([t[1] for t in b]), torch.stack([t[2] for t in b])


class EvalSet(torch.utils.data.Dataset):
    """All 3 s windows (1 s apart) of each clip, for one version."""
    def __init__(self, items, version):
        self.items = [(i, it) for i, it in enumerate(items) if feat_path(version, it["path"]).exists()]
        self.version = version

    def __len__(self):
        return len(self.items)

    def __getitem__(self, k):
        i, it = self.items[k]
        x = np.load(feat_path(self.version, it["path"])).astype(np.float32)
        starts = list(range(0, max(1, len(x) - WIN + 1), HOP))
        return i, [torch.from_numpy(x[s:s + WIN]) for s in starts]


def collate_eval(b):
    idx, wins = [], []
    for i, ws in b:
        idx += [i] * len(ws)
        wins += ws
    x, mask = pad(wins)
    return torch.tensor(idx), x, mask


class Net(nn.Module):
    def __init__(self, cell="gru", hid=128, layers=2, drop=0.3, n_layers_in=3, dim=None):
        dim = dim or FEAT_DIM
        super().__init__()
        self.lw = nn.Parameter(torch.zeros(n_layers_in))
        self.inp = nn.Sequential(nn.LayerNorm(dim), nn.Dropout(drop), nn.Linear(dim, hid), nn.GELU())
        self.cell = cell
        if cell == "gru":
            self.rnn = nn.GRU(hid, hid, layers, batch_first=True, dropout=drop)
        elif cell == "lstm":
            self.rnn = nn.LSTM(hid, hid, layers, batch_first=True, dropout=drop)
        self.drop = nn.Dropout(drop)
        self.state = nn.Linear(hid, len(STATES))
        self.av = nn.Linear(hid, 2)

    def forward(self, x, mask):
        x = (x * torch.softmax(self.lw, 0)[None, None, :, None]).sum(2)
        h = self.inp(x)
        if self.cell != "none":
            h, _ = self.rnn(h)
        m = mask.unsqueeze(-1).float()
        h = self.drop((h * m).sum(1) / m.sum(1).clamp(min=1))
        return self.state(h), torch.sigmoid(self.av(h))


def ccc(pred, gold):
    pm, gm = pred.mean(), gold.mean()
    cov = ((pred - pm) * (gold - gm)).mean()
    return 2 * cov / (pred.var(unbiased=False) + gold.var(unbiased=False) + (pm - gm) ** 2 + 1e-8)


def uar(pred, gold):
    rec = [float((pred[gold == c] == c).mean()) for c in range(len(STATES)) if (gold == c).any()]
    return float(np.mean(rec)), rec


@torch.no_grad()
def evaluate(model, items, version, dev, workers):
    ds = EvalSet(items, version)
    dl = torch.utils.data.DataLoader(ds, batch_size=64, num_workers=workers, collate_fn=collate_eval)
    n = len(items)
    prob, av, cnt = np.zeros((n, len(STATES))), np.zeros((n, 2)), np.zeros(n)
    model.eval()
    for idx, x, mask in dl:
        lo, a = model(x.to(dev), mask.to(dev))
        p = torch.softmax(lo, 1).cpu().numpy()
        a = a.cpu().numpy()
        for j, i in enumerate(idx.numpy()):
            prob[i] += p[j]
            av[i] += a[j]
            cnt[i] += 1
    ok = cnt > 0
    prob[ok] /= cnt[ok, None]
    av[ok] /= cnt[ok, None]
    gold = np.array([it["state"] for it in items])
    s = ok & (gold >= 0)
    u, rec = uar(prob[s].argmax(1), gold[s])
    gav = np.array([it["av"] for it in items])
    v = ok & ~np.isnan(gav[:, 0])
    ca = float(ccc(torch.tensor(av[v, 0]), torch.tensor(gav[v, 0])))
    cv = float(ccc(torch.tensor(av[v, 1]), torch.tensor(gav[v, 1])))
    return {"uar": u, "recall": dict(zip(STATES, rec)), "ccc_arousal": ca, "ccc_valence": cv,
            "clips": int(s.sum())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--cell", default="gru", choices=["gru", "lstm", "none"])
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--epochs", type=int, default=40)
    ap.add_argument("--patience", type=int, default=6)
    ap.add_argument("--batch", type=int, default=128)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--hid", type=int, default=128)
    ap.add_argument("--av_weight", type=float, default=1.0)
    ap.add_argument("--weights", default="inverse", choices=["inverse", "sqrt"],
                    help="class weights: biggest/this (inverse) or its square root (softer)")
    ap.add_argument("--person_weight", default="none", choices=["none", "sqrt"],
                    help="sqrt (8 Dec): draw each clip with chance 1/sqrt(clips of its person), so people with "
                         "many clips dominate less (full 1/n would replay 1-clip people ~1,200x)")
    ap.add_argument("--exclude", help="text file of clip paths whose state label is dropped from training "
                                      "(arousal/valence kept), e.g. data/exclude_heard_calm.txt")
    ap.add_argument("--omg_calm", action="store_true",
                    help="8 Dec: OMG-Emotion TRAINING clips whose human majority vote is neutral or happy also "
                         "train the state head as calm (natural speech; voters saw the video too)")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0, help="trial: first N train and val clips")
    a = ap.parse_args()

    random.seed(a.seed)
    np.random.seed(a.seed)
    torch.manual_seed(a.seed)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    out = ROOT / "models" / a.name
    out.mkdir(parents=True, exist_ok=True)

    train = load_items({"train"})
    if a.omg_calm:
        vote = {}
        for f in ("omg_TrainVideos.csv", "omg_ValidationVideos.csv", "omg_TestVideos_WithLabels.csv"):
            for r in csv.DictReader(open(DATA / "omg-emotion" / f, encoding="utf-8")):
                vote[(r["video"], Path(r["utterance"]).stem)] = r["EmotionMaxVote"]
        n = 0
        for it in train:
            p = Path(it["path"])
            if it["dataset"] == "omg" and vote.get((p.parent.name, p.stem)) in ("3", "4"):  # happy, neutral
                it["state"], n = STATES.index("calm"), n + 1
        print(f"omg_calm: {n} natural training clips now also labelled calm", flush=True)
    if a.exclude:
        drop = set(Path(a.exclude).read_text(encoding="utf-8").split())
        n = 0
        for it in train:
            if it["path"] in drop and it["state"] >= 0:
                it["state"], n = -1, n + 1
        train = [it for it in train if it["state"] >= 0 or not math.isnan(it["av"][0])]
        print(f"exclude: dropped the state label of {n} training clips", flush=True)
    val = load_items({"val"})
    if a.limit:
        random.shuffle(train)
        random.shuffle(val)
        train, val = train[:a.limit], val[:a.limit]
    counts = np.bincount([it["state"] for it in train if it["state"] >= 0], minlength=len(STATES))
    weights = counts.max() / np.maximum(counts, 1)
    if a.weights == "sqrt":
        weights = np.sqrt(weights)
    print(f"train {len(train)} clips, val {len(val)}; state counts {dict(zip(STATES, counts.tolist()))};"
          f" class weights {dict(zip(STATES, np.round(weights, 2).tolist()))}", flush=True)

    model = Net(a.cell, a.hid).to(dev)
    n_par = sum(p.numel() for p in model.parameters())
    cfg = vars(a) | {"params": n_par, "class_weights": weights.tolist(), "train_clips": len(train),
                     "val_clips": len(val), "device": torch.cuda.get_device_name(0) if dev == "cuda" else "cpu"}
    cfg["feats"] = FEAT_NAME
    json.dump(cfg, open(out / "config.json", "w"), indent=2)
    print(f"model {a.cell}: {n_par:,} settings", flush=True)

    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=1e-2)
    cw = torch.tensor(weights, dtype=torch.float32, device=dev)
    sampler = None
    if a.person_weight == "sqrt":
        per = Counter((it["dataset"], it["speaker"]) for it in train)
        pw = np.array([1 / np.sqrt(per[(it["dataset"], it["speaker"])]) for it in train])
        sampler = torch.utils.data.WeightedRandomSampler(torch.tensor(pw, dtype=torch.double), len(train),
                                                         replacement=True, generator=torch.Generator().manual_seed(a.seed))
        share = pw / pw.sum()
        top = sorted(per, key=lambda k: -per[k])[:3]
        print("person weights sqrt; top-3 people's share of draws: "
              f"{sum(share[i] for i, it in enumerate(train) if (it['dataset'], it['speaker']) in top):.3f} "
              f"(was {sum(per[k] for k in top) / len(train):.3f})", flush=True)
    dl = torch.utils.data.DataLoader(TrainSet(train), batch_size=a.batch, shuffle=sampler is None, sampler=sampler,
                                     num_workers=a.workers, collate_fn=collate_train, drop_last=True,
                                     persistent_workers=a.workers > 0)
    log = open(out / "log.csv", "w", newline="")
    lw = csv.writer(log)
    lw.writerow(["epoch", "loss", "val_select_uar"] + [f"{v}_{m}" for v in EVAL_VERSIONS
                                                       for m in ("uar", "ccc_a", "ccc_v")] + ["minutes"])
    best, best_ep, t0 = -1, 0, time.time()
    for ep in range(1, a.epochs + 1):
        model.train()
        tot, nb = 0.0, 0
        for x, mask, st, av in dl:
            x, mask, st, av = x.to(dev), mask.to(dev), st.to(dev), av.to(dev)
            lo, pav = model(x, mask)
            loss = torch.zeros((), device=dev)
            has = st >= 0
            if has.any():
                loss = loss + F.cross_entropy(lo[has], st[has], weight=cw)
            ok = ~torch.isnan(av[:, 0])
            if ok.sum() > 2:
                loss = loss + a.av_weight * (2 - ccc(pav[ok, 0], av[ok, 0]) - ccc(pav[ok, 1], av[ok, 1]))
            opt.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            tot += loss.item()
            nb += 1
        res = {v: evaluate(model, val, v, dev, a.workers) for v in EVAL_VERSIONS}
        sel = float(np.mean([res[v]["uar"] for v in SELECT_ON]))
        lw.writerow([ep, round(tot / max(nb, 1), 4), round(sel, 4)] +
                    [round(res[v][m], 4) for v in EVAL_VERSIONS for m in ("uar", "ccc_arousal", "ccc_valence")] +
                    [round((time.time() - t0) / 60, 1)])
        log.flush()
        print(f"ep {ep:2d} loss {tot / max(nb, 1):.3f}  val UAR phone {sel:.3f} clean {res['clean']['uar']:.3f}"
              f"  CCC a {res['amrnb_20']['ccc_arousal']:.3f} v {res['amrnb_20']['ccc_valence']:.3f}"
              f"  ({(time.time() - t0) / 60:.1f} min)", flush=True)
        if sel > best:
            best, best_ep = sel, ep
            torch.save(model.state_dict(), out / "best.pt")
            json.dump({"best_epoch": ep, "val_select_uar": sel, "val": res,
                       "layer_weights": torch.softmax(model.lw, 0).tolist()},
                      open(out / "results.json", "w"), indent=2)
        elif ep - best_ep >= a.patience:
            print(f"stopped: no gain for {a.patience} rounds", flush=True)
            break
    print(f"best round {best_ep}: val UAR (phone, mean of 3) {best:.3f} -> {out}")


if __name__ == "__main__":
    main()
