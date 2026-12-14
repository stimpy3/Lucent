"""Side experiment (12 Dec): does adding a Dravidian language (Tamil) to training help on unheard Dravidian speech?

Never touches data/splits.csv or the frozen models. Writes data/splits_side.csv:
  train  : as before + Rasa Tamil (both people) + EmoTa people of test quarters 1 and 2 (test already used)
  test   : EmoTa quarters 3 and 4 stay held out (never heard by the side model)
  side_test : Kannada (zenodo.org/records/6345107, CC BY 4.0; 3 adult women, 3 adult men): unheard language
and makes the phone copies and emotion2vec+ features for the added training clips only.
  python -I scripts/side_dravidian.py
  then, with LUCENT_FEATS=e2v_large LUCENT_SPLITS=splits_side.csv:
  train_gru.py --name gru_e2v_side_s42 ; train_calls.py --name calls_e2v_side_s42 --init models/gru_e2v_side_s42/best.pt ...
"""
import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np  # noqa: E402
from make_phone_copies import plan, work  # noqa: E402
from phone_sim import DATA, _load  # noqa: E402

FIELDS = ["dataset", "path", "speaker", "gender", "split", "state", "emotion"]
KANNADA_GENDER = {"01": "F", "02": "F", "05": "F", "04": "M", "06": "M", "13": "M"}
EMOTION = {"01": ("anger", "angry"), "02": ("sadness", "distressed"), "03": ("surprise", ""),
           "04": ("happiness", "calm"), "05": ("fear", "distressed"), "06": ("neutral", "calm")}


def split_rows():
    part = {(r["dataset"], r["speaker"]): r["part"] for r in csv.DictReader(open(DATA / "test_parts.csv", encoding="utf-8"))}
    rows, added = list(csv.DictReader(open(DATA / "splits.csv", encoding="utf-8"))), []
    for r in rows:
        key = (r["dataset"], r["speaker"])
        if r["split"] == "test" and (r["dataset"] == "rasa_tamil" or (r["dataset"] == "emota" and part[key] in "12")):
            r["split"] = "train"
            added.append(r)
    for f in sorted((DATA / "kannada" / "audio").glob("*.wav")):
        who, emo, _ = f.stem.split("-")
        rows.append({"dataset": "kannada", "path": f"kannada/audio/{f.name}", "speaker": who,
                     "gender": KANNADA_GENDER[who], "split": "side_test",
                     "emotion": EMOTION[emo][0], "state": EMOTION[emo][1]})
    with open(DATA / "splits_side.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, FIELDS)
        w.writeheader()
        w.writerows(rows)
    return [r for r in added if r["state"] in ("calm", "angry", "distressed")]


def main():
    added = split_rows()
    print(f"added to training: {len(added)} Tamil clips, {len({(r['dataset'], r['speaker']) for r in added})} people", flush=True)
    jobs = plan(added)
    with ProcessPoolExecutor(6) as ex:
        errors = [e for e in ex.map(work, jobs, chunksize=16) if e]
    print(f"phone copies: {len(jobs)}, errors {len(errors)}", errors[:3], flush=True)
    import torch
    from extract_e2v import E2VFeats, OUT
    todo = [(r["path"], "clean", r["path"]) for r in added] + [(j["path"], j["copy"], j["phone_path"]) for j in jobs]
    todo = [t for t in todo if not (OUT / t[1] / Path(t[0]).with_suffix(".npy")).exists()]
    print(f"features to make: {len(todo)}", flush=True)
    fx = E2VFeats("cuda" if torch.cuda.is_available() else "cpu")
    for k, (path, copy, src) in enumerate(todo):
        x = _load(DATA / src)
        if len(x) >= 800:
            d = OUT / copy / Path(path).with_suffix(".npy")
            d.parent.mkdir(parents=True, exist_ok=True)
            np.save(d, fx(x).astype(np.float16))
        if k % 500 == 0:
            print(f"  {k}/{len(todo)}", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
