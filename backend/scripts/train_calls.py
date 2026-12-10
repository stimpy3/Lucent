"""Train and score models on simulated calls (lucent/simcalls.py). Validation only.

Two ways to read a call, scored the same way (one reading per second):
  window  a clip model (scripts/train_gru.py) judges each second from the last 3 s only, no memory
          beyond that.  -> python -I scripts/train_calls.py --eval_only models/gru_s42 --name eval_gru_s42
  stream  a GRU trained on calls reads the whole call in order and keeps its memory.
          -> python -I scripts/train_calls.py --name calls_gru_s42 [--init models/gru_s42/best.pt]

Scores (on ~290 fixed validation calls, mobile line, no noise / 20 dB / 10 dB):
  second UAR      per-second state accuracy (average recall over calm/angry/distressed)
  flips/min       how often the predicted state changes, minus how often the truth changes (jumpiness)
  latch: caught   distress calls where the latch closed during the distressed part
         delay    seconds from the start of the distressed part to the latch closing (median)
         false    calls where the latch closed BEFORE any distressed part (incl. calm-only calls)
The latch is the real lucent/latch.py CallGuard, fed {"state", "confidence"} each second.
"""
import argparse
import csv
import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import numpy as np  # noqa: E402
import torch  # noqa: E402
import torch.nn.functional as F  # noqa: E402
from lucent.latch import CallGuard  # noqa: E402
from lucent.simcalls import STATES, build_pools, fixed_calls, load_call, make_call  # noqa: E402
from train_gru import FEAT_DIMS, FEAT_NAME, WIN, Net, ccc  # noqa: E402

DATA = ROOT / "data"


def av_lookup():
    return {r["path"]: (float(r["arousal"]), float(r["valence"]))
            for r in csv.DictReader(open(DATA / "feats" / "audeering.csv", encoding="utf-8"))}


def global_mean(n_clips=3000, seed=0):
    """Average WavLM features (3, 768) over a sample of TRAINING clips and copies: 'people in general'."""
    from lucent.simcalls import TRAIN_VERSIONS, feat_path
    rng = random.Random(f"gmean-{seed}")
    paths = sorted({p for pool in build_pools("train").values() for ps in pool.values() for p in ps})
    tot, n = np.zeros((3, FEAT_DIMS[FEAT_NAME])), 0
    for p in rng.sample(paths, min(n_clips, len(paths))):
        f = feat_path(rng.choice(TRAIN_VERSIONS), p)
        if not f.exists():
            f = feat_path("clean", p)
        x = np.load(f).astype(np.float64)
        tot += x.sum(0)
        n += len(x)
    return (tot / n).astype(np.float32)


def speaker_normalise(x, gmean, k):
    """Speaker normalisation, causal (8 Dec). Each step's features minus the caller's 'normal' plus the
    global mean, where normal = running average of the call so far, pulled towards the global mean:
        normal_t = (sum of x up to t + k * gmean) / (t + k)
    Early in a call normal ~ gmean, so a borrower distressed from the first word is compared with
    people in general, not with their own distressed voice. k (steps of 0.1 s) = how many steps of
    the caller's own voice count as much as the prior. x: (B, T, 3, 768)."""
    n = torch.arange(1, x.shape[1] + 1, device=x.device, dtype=x.dtype)[None, :, None, None]
    normal = (x.cumsum(1) + k * gmean) / (n + k)
    return x - normal + gmean


def load_call_model(model_dir, dev):
    """Load a call-trained model with its config (incl. speaker normalisation if it was trained with it)."""
    model_dir = Path(model_dir)
    cfg = json.load(open(model_dir / "config.json"))
    model = Net(cfg.get("cell", "gru"), 128, dim=FEAT_DIMS[cfg.get("feats", "wavlm")]).to(dev)
    model.feats = cfg.get("feats", "wavlm")
    model.load_state_dict(torch.load(model_dir / "best.pt", map_location=dev))
    if cfg.get("norm_k"):
        model.norm_k = cfg["norm_k"]
        model.gmean = torch.from_numpy(np.load(model_dir / "gmean.npy")).to(dev)
    return model


def stream_forward(model, x, mask):
    """Per-step outputs from a GRU/LSTM reading the whole call in order (causal)."""
    if getattr(model, "norm_k", 0):
        x = speaker_normalise(x, model.gmean, model.norm_k)
    x = (x * torch.softmax(model.lw, 0)[None, None, :, None]).sum(2)
    if model.cell == "none":
        # No memory: each step sees only the average of its last 3 s (WIN steps), like the clip model,
        # so a call-trained "none" model isolates what the GRU's memory adds.
        z = model.inp(x)
        c = torch.cat([torch.zeros_like(z[:, :1]), z.cumsum(1)], 1)
        idx = torch.arange(1, z.shape[1] + 1, device=z.device)
        lo = (idx - WIN).clamp(min=0)
        h = (c[:, idx] - c[:, lo]) / (idx - lo)[None, :, None]
    else:
        h, _ = model.rnn(model.inp(x))
    h = model.drop(h)
    return model.state(h), torch.sigmoid(model.av(h))


@torch.no_grad()
def predict(model, x, mode, dev):
    """One reading per second: probabilities (seconds, 3)."""
    model.eval()
    xt = torch.from_numpy(x)[None].to(dev)
    secs = np.arange(10, len(x) + 1, 10)  # end step of each second
    if mode == "stream":
        lo, _ = stream_forward(model, xt, torch.ones(1, len(x), dtype=torch.bool, device=dev))
        return torch.softmax(lo[0, secs - 1], 1).cpu().numpy()
    wins = [xt[0, max(0, e - WIN):e] for e in secs]
    T = max(len(w) for w in wins)
    xb = torch.zeros(len(wins), T, *x.shape[1:], device=dev)
    mb = torch.zeros(len(wins), T, dtype=torch.bool, device=dev)
    for i, w in enumerate(wins):
        xb[i, :len(w)] = w
        mb[i, :len(w)] = True
    lo, _ = model(xb, mb)
    return torch.softmax(lo, 1).cpu().numpy()


def score(model, calls, mode, dev):
    gold_all, pred_all, flips, n_min = [], [], 0.0, 0.0
    caught, delays, n_dist, false = 0, [], 0, 0
    for c in calls:
        x, y, _ = load_call(c)
        p = predict(model, x, mode, dev)
        secs = np.arange(10, len(x) + 1, 10)
        gold = y[secs - 1]
        pred = p.argmax(1)
        gold_all.append(gold)
        pred_all.append(pred)
        flips += np.sum(pred[1:] != pred[:-1]) - np.sum(gold[1:] != gold[:-1])
        n_min += len(pred) / 60
        g = CallGuard()
        closed_at = None
        for s, (k, conf) in enumerate(zip(pred, p.max(1))):
            d = g.step({"state": STATES[k], "confidence": float(conf)})
            if d.latched and closed_at is None:
                closed_at = s + 1  # seconds
        dist = [seg for seg in c["segments"] if seg[0] == "distressed"]
        first = dist[0][1] if dist else None
        if closed_at is not None and (first is None or closed_at < first):
            false += 1
        elif dist:
            n_dist += 1
            if closed_at is not None:
                caught += 1
                delays.append(closed_at - first)
    g, pr = np.concatenate(gold_all), np.concatenate(pred_all)
    rec = [float((pr[g == k] == k).mean()) for k in range(len(STATES))]
    no_dist = sum(1 for c in calls if not any(s[0] == "distressed" for s in c["segments"]))
    return {"second_uar": float(np.mean(rec)), "recall": dict(zip(STATES, rec)),
            "flips_per_min": float(flips / max(n_min, 1e-9)),
            "latch_caught": caught / max(n_dist, 1), "latch_median_delay_s": float(np.median(delays)) if delays else None,
            "latch_false_calls": false, "calls": len(calls), "calls_with_distress": n_dist + 0,
            "calls_without_distress": no_dist}


class CallSet(torch.utils.data.Dataset):
    def __init__(self, calls, av):
        self.calls, self.av = calls, av

    def __len__(self):
        return len(self.calls)

    def __getitem__(self, i):
        x, y, a = load_call(self.calls[i], self.av)
        return torch.from_numpy(x.astype(np.float16)), torch.from_numpy(y), torch.from_numpy(a)


def collate(b):
    T = max(len(t[0]) for t in b)
    x = torch.zeros(len(b), T, *b[0][0].shape[1:], dtype=torch.float16)
    y = torch.full((len(b), T), -1, dtype=torch.long)
    a = torch.full((len(b), T, 2), float("nan"))
    for i, (xi, yi, ai) in enumerate(b):
        x[i, :len(xi)], y[i, :len(yi)], a[i, :len(ai)] = xi, yi, ai
    return x, y, a


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--eval_only", help="score a clip model folder (window mode) and stop")
    ap.add_argument("--init", help="start from a clip model's best.pt")
    ap.add_argument("--exclude", help="text file of clip paths left out of the training calls")
    ap.add_argument("--cell", default="gru", choices=["gru", "lstm", "none"])
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--epochs", type=int, default=25)
    ap.add_argument("--patience", type=int, default=5)
    ap.add_argument("--calls_per_epoch", type=int, default=2000)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--lr", type=float, default=5e-4)
    ap.add_argument("--val_per_speaker", type=int, default=12)
    ap.add_argument("--timing", default="fixed", choices=["fixed", "varied", "long"], help="varied = random opening 5-60 s (8 Dec); long = anger up to 120 s, fades and returns (9 Dec; validates on varied)")
    ap.add_argument("--workers", type=int, default=0, help="0 = load in the main process (Windows shared memory failed with workers, 7 Dec)")
    ap.add_argument("--norm_k", type=int, default=0,
                    help="speaker normalisation strength in 0.1 s steps (0 = off; 200 = caller's own 20 s weigh as much as the prior)")
    a = ap.parse_args()
    random.seed(a.seed)
    np.random.seed(a.seed)
    torch.manual_seed(a.seed)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    out = ROOT / "models" / a.name
    out.mkdir(parents=True, exist_ok=True)
    val = fixed_calls("val", a.val_per_speaker, timing="varied" if a.timing == "long" else a.timing)
    print(f"{len(val)} validation calls, {sum(len(c['clips']) for c in val)} clips", flush=True)

    if a.eval_only:
        cfg = json.load(open(Path(a.eval_only) / "config.json"))
        model = Net(cfg["cell"], cfg["hid"]).to(dev)
        model.load_state_dict(torch.load(Path(a.eval_only) / "best.pt", map_location=dev))
        res = score(model, val, "window", dev)
        json.dump({"mode": "window", "model": a.eval_only, "val_calls": res}, open(out / "results.json", "w"), indent=2)
        print(json.dumps(res, indent=1))
        return

    model = Net(a.cell, 128).to(dev)
    if a.init:
        model.load_state_dict(torch.load(a.init, map_location=dev))
    if a.norm_k:
        g = global_mean()
        np.save(out / "gmean.npy", g)
        model.norm_k, model.gmean = a.norm_k, torch.from_numpy(g).to(dev)
        print(f"speaker normalisation on: k = {a.norm_k} steps", flush=True)
    excl = frozenset(Path(a.exclude).read_text(encoding="utf-8").split()) if a.exclude else frozenset()
    train_pools = build_pools("train", excl)
    av = av_lookup()
    counts = np.zeros(len(STATES))
    rng = random.Random(f"train-calls-{a.seed}")
    spks = sorted(train_pools)
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=1e-2)
    json.dump(vars(a) | {"feats": FEAT_NAME, "train_speakers": len(spks), "val_calls": len(val)}, open(out / "config.json", "w"), indent=2)
    log = open(out / "log.csv", "w", newline="")
    lw = csv.writer(log)
    lw.writerow(["epoch", "loss", "second_uar", "flips_per_min", "latch_caught", "latch_delay", "latch_false", "minutes"])
    best, best_ep, t0, cw = -1, 0, time.time(), None
    for ep in range(1, a.epochs + 1):
        calls = [make_call(rng, s, train_pools[s], timing=a.timing) for s in (rng.choice(spks) for _ in range(a.calls_per_epoch))]
        if cw is None:  # class weights from the steps of the first round's calls (biggest / this)
            for c in calls[:500]:
                for _, st, _ in c["clips"]:
                    counts[STATES.index(st)] += 1
            cw = torch.tensor(counts.max() / np.maximum(counts, 1), dtype=torch.float32, device=dev)
            print(f"{len(spks)} training people; class weights {np.round(cw.cpu().numpy(), 2).tolist()}", flush=True)
        dl = torch.utils.data.DataLoader(CallSet(calls, av), batch_size=a.batch, shuffle=True,
                                         num_workers=a.workers, collate_fn=collate)
        model.train()
        tot, nb = 0.0, 0
        for x, y, av_t in dl:
            x, y, av_t = x.to(dev).float(), y.to(dev), av_t.to(dev)
            lo, pav = stream_forward(model, x, None)
            loss = F.cross_entropy(lo.reshape(-1, len(STATES)), y.reshape(-1), weight=cw, ignore_index=-1)
            ok = ~torch.isnan(av_t[..., 0])
            if ok.sum() > 2:
                loss = loss + (2 - ccc(pav[..., 0][ok], av_t[..., 0][ok]) - ccc(pav[..., 1][ok], av_t[..., 1][ok]))
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            tot += loss.item()
            nb += 1
        res = score(model, val, "stream", dev)
        lw.writerow([ep, round(tot / nb, 4), round(res["second_uar"], 4), round(res["flips_per_min"], 2),
                     round(res["latch_caught"], 3), res["latch_median_delay_s"], res["latch_false_calls"],
                     round((time.time() - t0) / 60, 1)])
        log.flush()
        print(f"ep {ep:2d} loss {tot / nb:.3f}  second UAR {res['second_uar']:.3f}  flips/min {res['flips_per_min']:.2f}"
              f"  latch caught {res['latch_caught']:.2f} delay {res['latch_median_delay_s']} false {res['latch_false_calls']}"
              f"  ({(time.time() - t0) / 60:.1f} min)", flush=True)
        if res["second_uar"] > best:
            best, best_ep = res["second_uar"], ep
            torch.save(model.state_dict(), out / "best.pt")
            json.dump({"mode": "stream", "best_epoch": ep, "val_calls": res}, open(out / "results.json", "w"), indent=2)
        elif ep - best_ep >= a.patience:
            print(f"stopped: no gain for {a.patience} rounds", flush=True)
            break
    print(f"best round {best_ep}: second UAR {best:.3f} -> {out}")


if __name__ == "__main__":
    main()
