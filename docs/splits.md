# Lucent: locked data split (6 Dec 2026)

**Locked.** Do not change it. Never look at test results to choose models, thresholds or settings.
Rebuild exactly: `python -I scripts/make_splits.py` (seed 42). Output: `data/splits.csv` (git-ignored).

## The rule
No person's voice is in two parts. Split by speaker, 70 / 15 / 15, seed 42, even male/female mix where gender is known.
**If we cannot tell who is speaking, the clip is not used.** We decided not to guess speakers with a voice-matching model: not defensible.

| Part | Used for |
|---|---|
| Train | The model learns from it |
| Validation | Thresholds, settings, comparing versions |
| Test | Final numbers only. Run once, on Day 8 |

## State labels
| State | From |
|---|---|
| Calm | neutral, calm, happy (and Rasa CONV, Svarah) |
| Angry | angry |
| Distressed | sad, fear |
| Left out | disgust, surprise, sarcastic |
| Stressed, resigned | No clip labels. Stressed comes from the arousal/valence track; resigned from the rule in protocol.md |

## Result (clips / people)
| Dataset | Train | Validation | Test |
|---|---|---|---|
| CREMA-D | 4,273 / 63 | 947 / 14 | 951 / 14 |
| RAVDESS | 704 / 16 | 176 / 4 | 176 / 4 |
| SUBESCO | 3,000 / 12 | 1,000 / 4 | 1,000 / 4 |
| MaSERC | 305 / 45 | 55 / 9 | 55 / 9 |
| Hindi Kaggle | 1,000 / 4 | 500 / 2 | 500 / 2 |
| BhavVani | 3,098 / 3 | none | 1,411 / 2 |
| OMG-Emotion (videos) | 2,354 / 113 | 465 / 24 | 410 / 24 |
| Rasa Tamil | | | 1,917 / 2 (test only) |
| EmoTa | | | 936 / 22 (test only) |
| Indian English (humyn-labs) | | | 16 / 16 (test only) |
| Svarah | | | all (test only) |
| VocalSound (official split) | 15,531 | 1,855 | 3,591 |
| Nonspeech7k (official test; 15% of train as validation, by clip) | 5,352 | 937 | 725 |
| MUSAN noise (by file) | 651 | 139 | 140 |

Training with state labels: about 12,400 clips from 143 people (English 79, Bengali 12, Hindi 7, Marathi 45).

## Per-dataset notes
- **BhavVani:** only the 5 named speakers are used (coded b1–b5 in `splits.csv`; never write their names). Per gender, the named speaker with the fewest clips goes to test (1 F, 1 M). No BhavVani validation; Hindi validation is Kaggle. 1,621 clips with blank, "Others", "-" or "_" speakers are **dropped** (they could be a test speaker). A few clips carry the wrong gender; each speaker takes their majority gender. Blank emotions dropped, case fixed.
- **MaSERC:** speaker = first name in the file name. Recordings sharing a first name are kept together (some people seem to be recorded twice). 51 recordings with no name ("student 75" etc., 310 clips) are **dropped**. Gender unknown, so no gender balance. Label typos normalised (case, spaces); all surprise variants left out.
- **Hindi Kaggle:** 1 F + 1 M validation, 1 F + 1 M test, chosen at random.
- **OMG-Emotion:** split by YouTube video (`labels_by_video.csv`). Limit: the same YouTuber could appear in two videos; we cannot check this.
- **Nonspeech7k:** no speaker IDs, so its validation part is split by clip.

## Leak checks (all passed, 6 Dec)
- No speaker in two parts (every dataset); no OMG video in two parts.
- No identical audio file in two parts (MD5 of every file).
- No missing files.

## Added 7 Dec: Basis Global Emotions, Hindi (training only)
Access came 7 Dec, before any training. 857 clips, 47 speakers (25 F, 22 M), phone-recorded. Licence: Basis Data License 1.0 (research and commercial OK, no redistribution). Extracted with `scripts/extract_basis.py hi-IN`.
- Labels: the neutral reading is calm; medium/full readings get angry (angry), distressed (sad, afraid, crying), calm (calm, happy). Other emotions (excited, proud, ...) are left out. 482 clips used: calm 411, distressed 45, angry 26.
- **All 47 speakers go to training.** Why: only ~70 angry/distressed clips, so a 70/15/15 split left 2 distressed clips each in val and test, too few to measure anything. Decided before any results were seen.
- Hindi validation and test stay Kaggle + BhavVani. Basis people are new, so nothing above moved: all 54,173 locked rows checked unchanged (backup `data/splits_2026-12-06.csv`), all leak checks pass.
- Tamil part (ta-IN) may be added later as test only.

## Limits to state in the report
- Hindi trains on 54 voices (7 from BhavVani + Kaggle, 47 from Basis); Hindi is tested on 4 people. The model also learns from 136 voices in other languages; the Tamil test shows whether that carries over.
- Marathi test: 9 people, 55 clips. Small; report with that caveat.
