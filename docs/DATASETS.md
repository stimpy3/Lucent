# Lucent: datasets (single source of truth)

Last updated 5 Dec 2026. If any other file disagrees about data, **this file wins**.
The submitted Round 1 abstract (`Lucent_Abstract.md`, PDF) is a historical record and is not changed; its data plan is replaced by this file.

All data lives in `data/`, which git ignores. Never commit data or model weights trained on it.

## In use

| Dataset | What it is | Role | Pipeline step | Folder | Licence | Play in demo? |
|---|---|---|---|---|---|---|
| CREMA-D | 7,442 acted English clips, 91 actors, same 12 sentences in 6 emotions | Train, tune, test (held-out speakers); matched-text test | Reason | `data/crema-d/AudioWAV` | ODbL 1.0 (commercial OK) | Avoid; credit if shown |
| RAVDESS | 1,440 acted English clips, 24 actors, 2 sentences in 8 emotions | Train, tune, test (held-out speakers); matched-text test | Reason | `data/ravdess/audio` | CC BY-NC-SA 4.0 (non-commercial) | Avoid; credit if shown |
| BhavVani | 7,991 labelled Hindi clips (IIIT Delhi, Interspeech 2024), 7 emotions: Anger, Disgust, Enjoyment, Fear, Neutral, Sadness, Surprise | Train, tune, test (held-out speakers): the Hindi data | Reason | `data/bhavvani/audio` (16 kHz WAVs), `data/bhavvani/labels.csv` | Signed form: non-commercial, no sharing, protect identities (HF card says CC BY-NC 2.0) | **Never** |
| Hindi SER (Kaggle, ABVV) | 3,200 Hindi clips, 8 speakers (4 F, 4 M, aged 22–24), **same 10 sentences** in 8 emotions (anger, disgust, fear, happy, neutral, sad, sarcastic, surprise) × 5 sessions. Original recordings by Vishal Bhardwaj, Dept. of Computer Science, Atal Bihari Vajpayee Vishwavidyalaya (ABVV) | Second Hindi set with clean speaker IDs, so Hindi can be split by speaker; also a **Hindi same-sentence set**. Train / tune / test by speaker | Reason, test | `data/hindi_kaggle` (`labels.csv`) | ODbL 1.0; contents © original authors | Avoid; credit if shown |
| MUSAN (noise only) | 930 noise recordings | Mixed into training and test audio to mimic phone calls; noise tests | Perceive | `data/musan/noise` | CC BY 4.0 | Not needed |
| Svarah | Calm Indian-English speech from 19 states (AI4Bharat) | Test only: false alarms on Indian accents | Test | `data/svarah` | CC BY 4.0 | Avoid; credit if shown |
| OMG-Emotion | 3,229 natural English YouTube clips (5.8 h) with human arousal/valence | **Train, tune and test** (changed 6 Dec): the only human-rated arousal/valence data we have. Re-split by YouTube video because the official splits share videos: train 113 videos / 2,354 clips, val 24 / 465, test 24 / 410 (`labels_by_video.csv`, from `scripts/split_omg_by_video.py`; arousal rescaled from 0..1 to −1..+1) | Reason, test | `data/omg_audio` | CC BY-NC-SA 3.0; audio from others' YouTube videos | **Never** |
| Rasa Tamil | Tamil test split (AI4Bharat): 1,173 emotional + 744 calm clips, 2 speakers | **Test only**, never train or tune: unseen-language test | Test | `data/rasa_tamil` | CC BY 4.0 | Avoid; credit if shown |
| EmoTa | 936 Sri Lankan Tamil clips, 22 speakers (11 M, 11 F, aged 22–27), 19 sentences each in angry, happy, sad, neutral; fear for 11 speakers only. 48 kHz. Fleiss' κ 0.74. `metadata.csv` has speaker, gender, age, region, transcript | **Test only**, never train or tune: unseen-language test with Rasa Tamil (24 speakers in total). Also a Tamil same-sentence set | Test | `data/emota/data` | EmoTa Academic-Commercial Licence (CC BY-NC 4.0 plus terms): research only, cite, no redistribution or public sharing. Access form signed 6 Dec 2026 | **Never** |
| VocalSound | 21,024 non-speech clips from 3,365 people: **sigh**, sniff, laughter, cough, throat clearing, sneeze (MIT, ICASSP 2022) | Tune and test the crying/sigh red-flag tagger (sigh vs cough vs laugh). 3,504 clips per class; official splits by speaker in `datafiles/` | Perceive (red flags) | `data/vocalsound/audio_16k` (2.7 GB) | CC BY-SA 4.0 | Avoid; credit if shown |
| Nonspeech7k | 7,014 human non-speech clips: **crying**, screaming, breath, cough, laugh, sneeze, yawn (Rashid, Li & Du 2023). Fetched from the HF mirror CLAPv2/Nonspeech7k because Zenodo was down | Tune and test the crying red flag: 1,996 crying, 663 screaming, 1,850 breath, plus cough, laugh, sneeze, yawn (the "yawm" class is a typo for yawn). Script: `scripts/fetch_nonspeech7k.py` | Perceive (red flags) | `data/nonspeech7k` (16 kHz WAVs, `labels.csv`, 763 MB) | CC BY-NC-SA 4.0 (non-commercial; clips from freesound, YouTube, Aigei) | **Never** |
| MaSERC | 808 Marathi clips, 134 speakers (MIT-ADT Pune), one sentence "तू खरंच असं केलंस" in 6 emotions plus a monologue; 3 labellers, Cohen's κ ≥ 0.78 | **Indian-language matched-text set** (brief requirement); train/tune/test by speaker | Reason, test | `data/maserc` | CC BY 4.0 | Yes, with credit |
| SUBESCO | 7,000 Bengali clips, 20 speakers (SUST, Bangladesh), 10 sentences × 7 emotions | Second Indian-language matched-text set; train/tune/test by speaker | Reason, test | `data/subesco/SUBESCO` | CC BY 4.0 | Yes, with credit |
| Indian Emotional Speech Corpus (humyn-labs) | 16 Indian-English readings of one paragraph, emotion changes sentence by sentence (happy, sad, surprised, angry); age, gender, 4 regions | Test only: Indian-English emotion and region check. Not a true matched-text set | Test | `data/indian_english_emo` | CC BY 4.0 | Yes, with credit |

No team recordings: the team decided on 6 Dec not to record itself. Demo audio comes from CC BY 4.0 sets above (credited). Synthetic voices were tried and dropped (7 Dec).

**Known gap:** Indian English with the same sentence in different emotions. Status: attempted 7 Dec with Indic Parler-TTS (18 clips: Hindi, English, Marathi; calm, sad, angry); a listener could not tell the emotions apart, so not used. Report it as a gap. The model card says emotion prompts are not extensively tested for English or Hindi.

**BhavVani notes (6 Dec):**
- Status (6 Dec): complete. All 7,991 labelled clips have audio (train 6,266, val 881, test 844). To rebuild from the Drive zips: `python -I scripts/extract_bhavvani_audio.py <zips>` (Drive splits Train into 3 zips; the script skips clips already done).
- Speaker labels are coarse: 5 named speakers (coded b1–b5; never write their names, the licence asks to protect identities) plus "Others", "-" and 1,267 blank. The **same speakers appear in BhavVani's own train, val and test**, so its official split is not speaker-independent. Do not use it as is; split by named speaker ourselves (see [protocol.md](protocol.md)).
- Labels: 192 clips have no emotion, and 2 are lower-case ("enjoyment", "sadness"). Drop the blanks; normalise the case.
- About 430 clips in the zips have no label (dropped by the annotators). They stay on disk but are not in `labels.csv`. `test_178_7.mp4` is broken in the source and unlabelled.

**Clean-up note:** MaSERC file names have label typos ("suprise", "surpsise", "happy " with a space, "track 3surprise"). Handled in `scripts/make_splits.py` (case and spaces fixed; all surprise variants are left out anyway).

## Models used as tools (not datasets)

| Tool | Role | Licence |
|---|---|---|
| audEERING `wav2vec2-large-robust-12-ft-emotion-msp-dim` | Auto-scores arousal/valence for training clips (it was trained on MSP-Podcast). These are AI scores, not human ratings; say so in the report | CC BY-NC-SA 4.0 |
| WavLM (`microsoft/wavlm-base-plus`, chosen 7 Dec: small enough for the CPU speed target) | Turns audio into features | Microsoft's WavLM code is MIT; check the model card before any product use |
| Crying and sigh tagger | Red-flag cues; tuned and tested on Nonspeech7k (crying) and VocalSound (sigh) | Check its licence when chosen |

## Splits
- **LOCKED 6 Dec: see [splits.md](splits.md)** (script `scripts/make_splits.py`, output `data/splits.csv`). Clips with an unknown speaker are dropped (1,621 BhavVani, 310 MaSERC).
- Basis Global Emotions (Hindi, 47 phone-recorded speakers): added 7 Dec, **training only** (all 47 people; too few angry/distressed clips for a useful val/test part). See [splits.md](splits.md).
- Train / tune / test split by **speaker**, 70 / 15 / 15, seed 42 ([protocol.md](protocol.md)).
- Training languages: English, Hindi, Marathi, Bengali. Hindi = BhavVani + Hindi SER (Kaggle); the Kaggle set's 8 clearly identified speakers carry the Hindi speaker-independent test. Sarcastic is left out (not in our mapping); disgust and surprise are left out as everywhere else.
- The Kaggle details sheet holds actors' names: never copy them into docs, code or slides. Tune thresholds and settings only on validation data from these.
- Test-only sets (Svarah, Rasa Tamil, EmoTa) are never used for training or tuning. OMG-Emotion is no longer test-only: train on its re-split train part, keep its re-split test part locked.

## Not used, and why

| Dataset | Why not now |
|---|---|
| MSP-Podcast | Needs a signature from the college; too slow. Request after finals ([request_email.md](request_email.md)) |
| IEMOCAP | College email and possibly a professor's signature, 3–5 days or more |
| CMU-MOSEI | Official toolkit shares processed features, not raw audio |
| IITKGP-SEHSC (Hindi, named in the brief) | Only "on request" from the authors; too slow |
| DAIC-WOZ | Depression interviews; not needed for this plan |
| Basis Global Emotions (other languages) | Hindi part is used (see Splits). Tamil may be added later as test only; others not needed |
| EMNS, Emozionalmente, EmoGator, ESCorpus-PE | Single speaker, Italian, no cry/sigh category, or Spanish |
| Rasa, other languages | Only if a third language is attempted; fetch one language at a time |

## Citations
Cite every dataset above that is used, in the report and on a credits slide.
