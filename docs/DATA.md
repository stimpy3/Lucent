# Data

Everything lives in `backend/data/` (git-ignored). Never commit data, or weights trained on it, to a public repo. Cite every dataset used.

## Datasets

| Dataset | Content | Use | Licence | Play in demo? |
|---|---|---|---|---|
| CREMA-D | 7,442 acted English, 91 actors | train, val, test | ODbL 1.0 | avoid; credit |
| RAVDESS | 1,440 acted English, 24 actors | train, val, test | CC BY-NC-SA 4.0 | avoid; credit |
| BhavVani | 7,991 Hindi | train, test | signed: non-commercial, no sharing, protect identities | **never** |
| Hindi SER (Kaggle, ABVV) | 3,200 Hindi, 8 speakers | train, val, test | ODbL 1.0 | avoid; credit |
| Basis Global Emotions | 857 Hindi phone clips, 47 speakers | train only | Basis Data License 1.0, no redistribution | short excerpts |
| MaSERC | 808 Marathi, one sentence | train, val, test | CC BY 4.0 | yes, credit |
| SUBESCO | 7,000 Bengali, 20 speakers | train, val, test | CC BY 4.0 | yes, credit |
| OMG-Emotion | 3,229 natural English, human arousal/valence | train, val, test | CC BY-NC-SA 3.0, YouTube audio | **never** |
| Indian Emotional Speech Corpus | 16 Indian-English readings | test only | CC BY 4.0 | yes, credit |
| Rasa Tamil | 1,917 clips, 2 speakers | test only | CC BY 4.0 | avoid; credit |
| EmoTa | 936 Sri Lankan Tamil, 22 speakers | test only | signed: research only, no sharing | **never** |
| Svarah | calm Indian-accented English | test only (false alarms) | CC BY 4.0 | avoid; credit |
| MUSAN (noise) | 930 files | augmentation | CC BY 4.0 | not needed |
| VocalSound | sigh, sniff, cough, ... | sound tagger | CC BY-SA 4.0 | avoid; credit |
| Nonspeech7k | crying, screaming, ... | sound tagger | CC BY-NC-SA 4.0 | **never** |

Models used as tools: emotion2vec+ (FunASR model licence 1.1; confirm with organisers), WavLM (check the model card), audEERING emotion model (CC BY-NC-SA 4.0), EfficientAT (MIT).

A hackathon entry is non-commercial. A real product could not use RAVDESS, BhavVani, OMG-Emotion, EmoTa, Nonspeech7k or the audEERING model without new licences.

## Labels

| State | Dataset emotions |
|---|---|
| Calm | neutral, calm, happy |
| Angry | angry |
| Distressed | sad, fear |
| Left out | disgust, surprise, sarcastic |

Stressed and resigned have no labelled data; they are rules.

## The locked split

By speaker, 70/15/15, seed 42, balanced by gender where known. Rebuild with `python -I scripts/make_splits.py` (writes `data/splits.csv`). **Do not change it. Do not tune on test.** A clip whose speaker is unknown is dropped, never guessed.

| Dataset (clips / people) | Train | Validation | Test |
|---|---|---|---|
| CREMA-D | 4,273 / 63 | 947 / 14 | 951 / 14 |
| RAVDESS | 704 / 16 | 176 / 4 | 176 / 4 |
| SUBESCO | 3,000 / 12 | 1,000 / 4 | 1,000 / 4 |
| MaSERC | 305 / 45 | 55 / 9 | 55 / 9 |
| Hindi Kaggle | 1,000 / 4 | 500 / 2 | 500 / 2 |
| BhavVani | 3,098 / 3 | none | 1,411 / 2 |
| Basis Hindi | 482 / 47 | none | none |
| OMG-Emotion (videos) | 2,354 / 113 | 465 / 24 | 410 / 24 |

Leak checks pass: no speaker or video in two parts, and no identical audio file (MD5).

Notes:

- BhavVani: only 5 named speakers are used, coded b1–b5. Never write their names. Never copy actor names from the Kaggle details sheet.
- OMG-Emotion: official splits share videos, so it is split by video.
- Basis: too few angry/sad clips to test on, so all go to training.

## Gaps

- No Indian-English same-sentence set. AI voices were tried and could not be told apart.
- Few speakers: 2 Hindi validation people; Marathi test is 55 clips.
- A few people supply most clips (top 3 are 24% of training clips).
- Ages are mostly young or unknown.
- The team records no datasets. The only recordings are demo takes ([DEMO.md](DEMO.md)), never used for training or accuracy claims.
