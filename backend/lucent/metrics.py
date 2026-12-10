"""The brief's metrics, as plain functions (tests/test_metrics.py)."""
import numpy as np


def ccc(a, b):
    """Concordance correlation coefficient: 1 = same values, 0 = unrelated."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    spread = a.var() + b.var() + (a.mean() - b.mean()) ** 2
    return float(2 * np.mean((a - a.mean()) * (b - b.mean())) / spread) if spread else 0.0


def uar(gold, pred):
    """Unweighted average recall over the classes present in `gold`."""
    gold, pred = np.asarray(gold), np.asarray(pred)
    return float(np.mean([(pred[gold == k] == k).mean() for k in np.unique(gold)]))


def recall_at_false_alarm(positive, score, rate=0.05):
    """Recall of the positives at the lowest cut that flags at most `rate` of the negatives.
    Returns (recall, cut): flagged means score > cut."""
    positive, score = np.asarray(positive, bool), np.asarray(score, float)
    if positive.all() or not positive.any():
        raise ValueError("needs both positives and negatives")
    negatives = np.sort(score[~positive])[::-1]
    cut = negatives[int(np.floor(rate * len(negatives)))]
    return float((score[positive] > cut).mean()), float(cut)
