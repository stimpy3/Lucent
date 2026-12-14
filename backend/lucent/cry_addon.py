"""Crying add-on (10 Dec, small neural net since 11 Dec; docs/HOW_IT_WORKS.md section 14, "crying in calls").

Why: the emotion model alone handed off only 22% of calls where the borrower cries. Decision (Sohan, 10 Dec):
adult crying, foreground or background, is distress; a child crying never is.

Every speaking second, on the same 3 s window the emotion model reads: the sound tagger's 527 scores and
emotion2vec+ (pooled over the window) go into a small neural net -> P(adult crying). Over the strict cut
(set on training windows only) in 2 speaking seconds in a row -> red flag "crying" (lucent/pipeline.py),
which closes the latch. Trained at commit 4b29ad2 (backend/scripts/train_cry_addon.py); weights in models/cry_addon/ (git-ignored).
"""
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DIR = ROOT / "models" / "cry_addon"


def features(tag527, e2v_pooled):
    """Rows of log(tagger scores) + pooled emotion2vec+ (3 x 1024 flattened)."""
    t = np.log(np.asarray(tag527, np.float32).reshape(-1, 527) + 1e-6)
    return np.hstack([t, np.asarray(e2v_pooled, np.float32).reshape(len(t), -1)])


def new_model():
    """Small neural net (11 Dec). With the same strict cut it beat boosted trees (version F) on borrower-crying
    calls (94/88/66% vs 84/72/60%) with the same zero extra hand-offs on calm and baby calls."""
    from sklearn.neural_network import MLPClassifier
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    return make_pipeline(StandardScaler(), MLPClassifier((64,), alpha=1e-2, early_stopping=True, max_iter=300,
                                                         random_state=0))


class CryAddon:
    def __init__(self, model_dir=DEFAULT_DIR):
        import joblib
        b = joblib.load(Path(model_dir) / "model.joblib")
        self.model, self.cut = b["model"], float(b["cut"])
        self.k = list(self.model.classes_).index("adult")

    def p_adult(self, tag527, e2v_pooled):
        return float(self.model.predict_proba(features(tag527, e2v_pooled))[0, self.k])


def load_default():
    """The add-on if it has been trained here, else None (calls then run without it)."""
    if not (DEFAULT_DIR / "model.joblib").exists():
        return None
    from lucent.sarvam import load_key
    addon, demo_cut = CryAddon(), load_key(name="LUCENT_CRY_CUT")
    if demo_cut:          # a demo only, set in .env: more hand-offs, and not what was tested
        addon.cut = float(demo_cut)
    return addon
