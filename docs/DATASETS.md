# Lucent: data (single source of truth)

Last updated 8 Dec 2026. If any other file disagrees about data, **this file wins**.
Everything about data is here: each dataset and its licence, how emotions map to states, the locked split, and the data rules.
The submitted Round 1 abstract (`Lucent_Abstract.md`, PDF) is a historical record and is not changed; its data plan is replaced by this file.

All data lives in `data/`, which git ignores. Never commit data or model weights trained on it.

## 1. In use

| Dataset | What it is | Role | Pipeline step | Folder | Licence | Play in demo? |
|---|---|---|---|---|---|---|
| CREMA-D | 7,442 acted English clips, 91 actors, same 12 sentences in 6 emotions | Train, tune, test (held-out speakers); matched-text test | Reason | `data/crema-d/AudioWAV` | ODbL 1.0 (commercial OK) | Avoid; credit if shown |
| RAVDESS | 1,440 acted English clips, 24 actors, 2 sentences in 8 emotions | Train, tune, test (held-out speakers); matched-text test | Reason | `data/ravdess/audio` | CC BY-NC-SA 4.0 (non-commercial) | Avoid; credit if shown |
| BhavVani | 7,991 labelled Hindi clips (IIIT Delhi, Interspeech 2024), 7 emotions: Anger, Disgust, Enjoyment, Fear, Neutral, Sadness, Surprise | Train, tune, test (held-out speakers): the Hindi data | Reason | `data/bhavvani/audio` (16 kHz WAVs), `data/bhavvani/labels.csv` | Signed form: non-commercial, no sharing, protect identities (HF card says CC BY-NC 2.0) | **Never** |
| Hindi SER (Kaggle, ABVV) | 3,200 Hindi clips, 8 speakers (4 F, 4 M, aged 22–24), **same 10 sentences** in 8 emotions (anger, disgust, fear, happy, neutral, sad, sarcastic, surprise) × 5 sessions. Original recordings by Vishal Bhardwaj, Dept. of Computer Science, Atal Bihari Vajpayee Vishwavidyalaya (ABVV) | Second Hindi set with clean speaker IDs, so Hindi can be split by speaker; also a **Hindi same-sentence set**. Train / tune / test by speaker | Reason, test | `data/hindi_kaggle` (`labels.csv`) | ODbL 1.0; contents © original authors | Avoid; credit if shown |
| Basis Global Emotions (Hindi) | 857 phone-recorded Hindi clips, 47 speakers (25 F, 22 M). Access came 7 Dec | **Training only** (all 47 speakers; see section 4) | Reason | `data/basis/hi-IN` (from `scripts/extract_basis.py hi-IN`) | Basis Data License 1.0 (research and commercial OK, no redistribution) | Short excerpts only (rules in [PLAN.md](../PLAN.md)) |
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

No team recordings: the team decided on 6 Dec not to record itself. Demo audio comes from CC BY 4.0 sets above (credited), plus Sohan's own "haan ji" demo recordings (demo only, see [PLAN.md](../PLAN.md)). Synthetic voices were tried and dropped (7 Dec).

**Known gap:** Indian English with the same sentence in different emotions. Status: attempted 7 Dec with Indic Parler-TTS (18 clips: Hindi, English, Marathi; calm, sad, angry); a listener could not tell the emotions apart, so not used. Report it as a gap. The model card says emotion prompts are not extensively tested for English or Hindi.

**BhavVani notes (6 Dec):**
- Status (6 Dec): complete. All 7,991 labelled clips have audio (train 6,266, val 881, test 844). To rebuild from the Drive zips: `python -I scripts/extract_bhavvani_audio.py <zips>` (Drive splits Train into 3 zips; the script skips clips already done).
- Speaker labels are coarse: 5 named speakers (coded b1–b5; never write their names, the licence asks to protect identities) plus "Others", "-" and 1,267 blank. The **same speakers appear in BhavVani's own train, val and test**, so its official split is not speaker-independent. Do not use it as is; we split by named speaker ourselves (section 4).
- Labels: 192 clips have no emotion, and 2 are lower-case ("enjoyment", "sadness"). Drop the blanks; normalise the case.
- About 430 clips in the zips have no label (dropped by the annotators). They stay on disk but are not in `labels.csv`. `test_178_7.mp4` is broken in the source and unlabelled.

**Clean-up note:** MaSERC file names have label typos ("suprise", "surpsise", "happy " with a space, "track 3surprise"). Handled in `scripts/make_splits.py` (case and spaces fixed; all surprise variants are left out anyway).

The Kaggle details sheet holds actors' names: never copy them into docs, code or slides.

Added 12 Dec, **test only, after the locked test** (unheard-language checks; results in HOW_IT_WORKS.md section 14). Never trained on.

| Set | What was used | Licence |
|---|---|---|
| Kannada emotional speech (Zenodo 6345107) | 216 clips, 6 adults (3 F, 3 M); ages 10–12 excluded | CC BY 4.0 |
| Basis Global Emotions, Gujarati, Punjabi, Telugu | single clips only: too few per person for calls | Basis Data License 1.0 |
| EmoDB (German, acted) | 10 actors, 535 clips | listed as CC0 by audeering (v2.0); the original download carries no formal licence |
| CaFE (Canadian French, acted; Zenodo 1478765) | 11 actors (actor 07, aged 15, excluded) | CC BY-NC-SA 4.0 (non-commercial) |

## 2. Data rules

- Split by speaker. No speaker appears in two of train, validation and test (section 4).
- Tune thresholds and settings only on validation data. The test set is opened once, at the end.
- Test-only sets (Svarah, Rasa Tamil, EmoTa, Indian Emotional Speech Corpus) are never used for training or tuning.
- Team recordings are for the demo and safety checks only. Never train on them or claim accuracy from them (they are scripted).
- Simulated calls: join clips from one speaker, calm clips first for the 15–20 s baseline (see [HOW_IT_WORKS.md](HOW_IT_WORKS.md) section 10).
- Arousal/valence from the audEERING model are auto-scores. CCC against them measures agreement with that model, not with human raters.
- DECIDED (6 Dec): also **train on OMG-Emotion's human arousal/valence**, re-split by YouTube video (its official splits share videos). Report CCC on the OMG test part as the human-rated result. Team rating of clips: not doing.
- Training languages: English, Hindi, Marathi, Bengali.

### Languages (from the brief)
- Matched-text set: the brief asks for **Indian English and at least one Indian language** and recommends self-recording. The team chose not to record (6 Dec). Indian languages: **MaSERC (Marathi), SUBESCO (Bengali) and Hindi SER (Kaggle, 10 sentences × 8 emotions)**, real voices. Indian English: the known gap above. State this in the report.
- Evaluation: telephone-quality audio, on **at least one Indian language or Indian English** (Svarah, BhavVani, Kaggle Hindi).
- Report results by region or language.
- Stretch goal: more than one Indian language.

### Unseen-language test: Tamil (DECIDED 5 Dec)
- **Test only. Never train on it, and never use it to tune thresholds or settings.**
- Why: the claim is "Lucent detects distress in a language it never heard". Any training or tuning on Tamil breaks that claim.
- **Rasa Tamil** (AI4Bharat, CC BY 4.0) test split: emotional clips plus calm conversational clips, 1 female and 1 male speaker. Distress = ANGER, SAD, FEAR; not distress = HAPPY, CONV. SURPRISE and DISGUST are left out, matching the main grouping. Limit: only 2 speakers and studio-quality acted speech.
- ADDED (6 Dec): **EmoTa** (Sri Lankan Tamil, 22 speakers, 11 M / 11 F), same rule. Together with Rasa: 24 Tamil speakers. Distress = angry, sad, fear; not distress = happy, neutral. Fear exists for 11 speakers only; report per emotion. Limit: acted, young speakers (22–27), Sri Lankan Tamil.

## 3. From emotion labels to states

Public data has no "borrower distress" label, so dataset emotions stand in for it. Same grouping for every dataset.

| State | From |
|---|---|
| Calm | neutral, calm, happy (BhavVani Enjoyment, Rasa CONV, Svarah) |
| Angry | angry (BhavVani Anger, Rasa ANGER, EmoTa angry, Kaggle anger, MaSERC/SUBESCO anger) |
| Distressed | sad, fear |
| Left out | disgust, surprise, sarcastic |
| Stressed, resigned | No clip labels them. Both are rules on the model's outputs ([HOW_IT_WORKS.md](HOW_IT_WORKS.md) section 4) |

History: on 5 Dec angry was grouped with distress. On 6 Dec **angry became its own state**, so distress = sad and fearful only. The binary "distress recall at 5% false alarms" is reported both ways ([HOW_IT_WORKS.md](HOW_IT_WORKS.md) section 11).

Limit: this is acted emotion, not real collection calls.

## 4. The locked split (6 Dec 2026)

**Locked.** Do not change it. Never look at test results to choose models, thresholds or settings.
Rebuild exactly: `python -I scripts/make_splits.py` (seed 42). Output: `data/splits.csv` (git-ignored).

### The rule
No person's voice is in two parts. Split by speaker, 70 / 15 / 15, seed 42, even male/female mix where gender is known.
**If we cannot tell who is speaking, the clip is not used.** We decided not to guess speakers with a voice-matching model: not defensible.

| Part | Used for |
|---|---|
| Train | The model learns from it |
| Validation | Thresholds, settings, comparing versions |
| Test | Final numbers only. Run once, at the end |

### Result (clips / people)
| Dataset | Train | Validation | Test |
|---|---|---|---|
| CREMA-D | 4,273 / 63 | 947 / 14 | 951 / 14 |
| RAVDESS | 704 / 16 | 176 / 4 | 176 / 4 |
| SUBESCO | 3,000 / 12 | 1,000 / 4 | 1,000 / 4 |
| MaSERC | 305 / 45 | 55 / 9 | 55 / 9 |
| Hindi Kaggle | 1,000 / 4 | 500 / 2 | 500 / 2 |
| BhavVani | 3,098 / 3 | none | 1,411 / 2 |
| Basis Hindi (added 7 Dec) | 482 / 47 | | |
| OMG-Emotion (videos) | 2,354 / 113 | 465 / 24 | 410 / 24 |
| Rasa Tamil | | | 1,917 / 2 (test only) |
| EmoTa | | | 936 / 22 (test only) |
| Indian English (humyn-labs) | | | 16 / 16 (test only) |
| Svarah | | | all (test only) |
| VocalSound (official split) | 15,531 | 1,855 | 3,591 |
| Nonspeech7k (official test; 15% of train as validation, by clip) | 5,352 | 937 | 725 |
| MUSAN noise (by file) | 651 | 139 | 140 |

Training with state labels, before Basis: about 12,400 clips from 143 people (English 79, Bengali 12, Hindi 7, Marathi 45).

### Per-dataset notes
- **BhavVani:** only the 5 named speakers are used (coded b1–b5 in `splits.csv`; never write their names). Per gender, the named speaker with the fewest clips goes to test (1 F, 1 M). No BhavVani validation; Hindi validation is Kaggle. 1,621 clips with blank, "Others", "-" or "_" speakers are **dropped** (they could be a test speaker). A few clips carry the wrong gender; each speaker takes their majority gender. Blank emotions dropped, case fixed.
- **MaSERC:** speaker = first name in the file name. Recordings sharing a first name are kept together (some people seem to be recorded twice). 51 recordings with no name ("student 75" etc., 310 clips) are **dropped**. Gender unknown, so no gender balance. Label typos normalised (case, spaces); all surprise variants left out.
- **Hindi Kaggle:** 1 F + 1 M validation, 1 F + 1 M test, chosen at random. Its 8 clearly identified speakers carry the Hindi speaker-independent test.
- **OMG-Emotion:** split by YouTube video (`labels_by_video.csv`). Limit: the same YouTuber could appear in two videos; we cannot check this.
- **Nonspeech7k:** no speaker IDs, so its validation part is split by clip.
- **Basis Global Emotions (Hindi), added 7 Dec, training only.** Extracted with `scripts/extract_basis.py hi-IN`.
  - Labels: the neutral reading is calm; medium/full readings get angry (angry), distressed (sad, afraid, crying), calm (calm, happy). Other emotions (excited, proud, ...) are left out. 482 clips used: calm 411, distressed 45, angry 26.
  - **All 47 speakers go to training.** Why: only ~70 angry/distressed clips, so a 70/15/15 split left 2 distressed clips each in val and test, too few to measure anything. Decided before any results were seen.
  - Hindi validation and test stay Kaggle + BhavVani. Basis people are new, so nothing above moved: all 54,173 locked rows checked unchanged (backup `data/splits_2026-12-06.csv`), all leak checks pass.
  - Tamil part (ta-IN) may be added later as test only.

### Leak checks (all passed, 6 Dec; re-checked 7 Dec after Basis)
- No speaker in two parts (every dataset); no OMG video in two parts.
- No identical audio file in two parts (MD5 of every file).
- No missing files.

### Limits to state in the report
- Hindi trains on 54 voices (7 from BhavVani + Kaggle, 47 from Basis); Hindi is tested on 4 people. The model also learns from 136 voices in other languages; the Tamil test shows whether that carries over.
- Marathi test: 9 people, 55 clips. Small; report with that caveat.

## 5. Models used as tools (not datasets)

| Tool | Role | Licence |
|---|---|---|
| audEERING `wav2vec2-large-robust-12-ft-emotion-msp-dim` | Auto-scores arousal/valence for training clips (it was trained on MSP-Podcast). These are AI scores, not human ratings; say so in the report | CC BY-NC-SA 4.0 ("research purpose only"; commercial = paid devAIce licence) |
| WavLM (`microsoft/wavlm-base-plus`, chosen 7 Dec: small enough for the CPU speed target) | Turns audio into features | Microsoft's WavLM code is MIT; check the model card before any product use |
| Crying and sigh tagger | Red-flag cues; tuned and tested on Nonspeech7k (crying) and VocalSound (sigh) | Check its licence when chosen |

## 6. Licences: could Lucent ship as a product? (checked 30 Nov 2026)

A student hackathon entry is non-commercial research, so every dataset above is fine to use if each licence is respected. A real product is different:

| Commercial use | Datasets and models |
|---|---|
| ✅ Allowed | CREMA-D (ODbL: attribution, share-alike on derived databases), Hindi SER Kaggle (ODbL), MUSAN, Svarah, Rasa, MaSERC, SUBESCO, Indian Emotional Speech Corpus (CC BY 4.0), VocalSound (CC BY-SA), Basis (no redistribution) |
| ❌ Not without a paid or new licence | RAVDESS (commercial licence can be bought), audEERING model, BhavVani, OMG-Emotion, EmoTa, Nonspeech7k |
| ⚠️ Check first | WavLM model card |

Rules for every licensed dataset: never put data or weights trained on licensed data in the public repo; cite each dataset in the finals report.

## 7. Not used, and why

| Dataset | Why not now |
|---|---|
| MSP-Podcast | Needs a signature from the college; too slow. Request after finals (draft email in [PLAN.md](../PLAN.md)). One signature can cover IEMOCAP too |
| IEMOCAP | College email and possibly a professor's signature, 3–5 days or more. Licence: internal research only, no commercial use, consult SAIL before publishing results |
| CMU-MOSEI | Official toolkit shares processed features, not raw audio (dropped 5 Dec) |
| IITKGP-SEHSC (Hindi, named in the brief) | Only "on request" from IIT Kharagpur authors; too slow |
| DAIC-WOZ | Depression interviews; not needed for this plan (non-commercial EULA, manual approval) |
| Switchboard | Paid (LDC) |
| Basis Global Emotions (other languages) | Hindi part is used. Tamil may be added later as test only; others not needed |
| EMNS, Emozionalmente, EmoGator, ESCorpus-PE | Single speaker, Italian, no cry/sigh category, or Spanish |
| Rasa, other languages | Only 2 speakers per language. Only if a third language is attempted; fetch one language at a time (full set is 388 GB) |

### Search for real, labelled collection-call audio (13 Dec)

Looked for real debt-collection or finance calls, labelled with our states, in Indian languages. **Found none we can use.** A web search, not a full survey: absence here is not proof.

| Found | What it is | Why we can't use it |
|---|---|---|
| CC-Debt ([Martín-Doñas et al. 2024](https://aclanthology.org/2024.icnlsp-1.14.pdf)) | Real **Spanish** debt-collection calls, 30.5 h labelled (emotion, arousal, valence), from a company | The paper gives no release or request route |
| [MeghanaKap/speech-to-speech-collections](https://huggingface.co/datasets/MeghanaKap/speech-to-speech-collections) | Real **Hindi/Hinglish** collection-bot calls (176), call outcomes (promise, refuse, dispute) | No emotion labels; gated, "internal research on speech-to-speech models" only; publisher not named |
| NSED ([Abhishek & Bhattacharyya 2023](https://arxiv.org/abs/2308.03150)) | Real Hindi-English customer-care calls (car servicing), emotion + arousal/valence | Paper says it "remains a proprietary dataset" |
| CusEmo ([Feng & Devillers 2023](https://arxiv.org/abs/2310.02281)) | Real French call-centre calls, arousal/valence | Not public |
| [AxonData](https://huggingface.co/datasets/AxonData/multilingual-call-center-speech-dataset) call-centre sets | Sold call audio, some finance | Cards list no emotion labels |

None has calm / angry / distressed / stressed / resigned together. Open routes: ask Perfios for sample calls; record our own consented role-play collection calls over a real phone line and label them by ear (still acted, but the right domain and channel).

## 8. Citations
Cite every dataset above that is used, in the report and on a credits slide.

## 9. Data challenges: bias and balance (8 Dec 2026)
Every data problem we hit, what we did, and whether it is fixed. Numbers are measured from `data/splits.csv` and validation results (test set not opened). Fixed = solved and checked; Partly = reduced or only checked later; Open = not solved yet.

### Who is in the data
| Challenge | Numbers | What we did | Status |
|---|---|---|---|
| Same person in training and test makes scores look too good | | Split by person (70/15/15); clips with unknown speaker dropped, never guessed; MD5 check: no identical audio in two parts | Fixed |
| **Few speakers for some languages** | Training people: English 79, Hindi 54, Marathi 45, Bengali 12. Validation Hindi: only **2 people**; test Hindi: 4; Marathi test: 9 people, 55 clips | Added Basis (+47 Hindi voices, all to training). Small-sample results are reported with that warning | Partly: Hindi results rest on very few people |
| **A few people make most of the clips** | Top 3 people (all BhavVani) = 3,098 of 12,862 training clips (24%); top 10 = 38%. About 2,100 of 2,548 Hindi calm clips come from 7 actors | Nothing yet: training balances emotions, not people | **Open.** Candidate fixes: weight each person equally in training; speaker normalisation |
| **Speaker-specific voice**: some people's normal voice sounds "distressed" | 3 of 24 validation people: calm read as distressed 37% of the time (others 4%) | Speaker normalisation (PLAN.md, today's step 1) | **Open, being tested** |
| **Language-specific error** | Calm seconds read as distressed: Bengali 2%, English 7–17%, Hindi 27–29% (only 2 people) | Same fix as above; more Hindi speakers if possible | **Open** |
| Gender balance | Training people: 74 M, 71 F, 45 unknown (MaSERC gives no gender). Validation 12/12, test 25/25 | Kept balanced where known; results reported by gender | Partly: 45 people have no gender |
| Age | Actors are mostly young (Kaggle 22–24, EmoTa 22–27); most sets give no age | Stated as a limit; the brief asks for age bands | Open (data doesn't exist) |
| Unseen language | | Tamil (24 people) is test-only, never trained or tuned on | Fixed by design |

### What the clips say and how they sound
| Challenge | Numbers | What we did | Status |
|---|---|---|---|
| **Emotion imbalance** | Training clips: calm 5,823, distressed 4,316, angry 2,723 | Class weights (rare emotions count more). Full weights pushed calm people to "upset"; softer (square-root) weights lifted calm recall 0.69 → 0.73 with the same overall score | Fixed |
| Basis has very few angry/sad clips | ~70 angry/distressed clips in total | All 47 Basis people go to training, so val/test aren't left with 2 clips each | Fixed |
| No data is labelled "borrower distress" | | Stand-in: acted sad + fear = distressed (section 3) | Partly: acted ≠ real; checked on natural speech (OMG-Emotion) at the locked test |
| No clips labelled "stressed" | | Rule instead: energy above the person's own normal, not angry or distressed | Fixed by design |
| Same sentences spoken many times: the model could learn words instead of voice | CREMA-D 12 sentences, Kaggle 10, SUBESCO 10, MaSERC 1 | Matched-text test (same words, different emotions) is planned; split by person | Partly: test not run yet |
| Acted emotion is stronger than real emotion | | Test on natural speech at the locked test (OMG-Emotion, Svarah for false alarms) | Partly |
| Studio audio, but real calls are phone audio | | Phone simulation (8 kHz, phone band, G.711/AMR-NB codec, noise from the clip's own split) | Fixed (simulated, not real phone lines) |
| Each recording set sounds different (studio, microphone) | | Not measured on its own. Possible that some of the language gap is a studio gap | Open, hypothesis |
| **BhavVani test labels are unreliable** | 12 Dec, after test quarter 1. Sohan listened to `b4`'s clips: movie-clip style, loud and over-acted, random music and sound effects, clips cut mid-word, a single word labelled distressed. Of `b4`'s 570 "calm" clips, 410 are original label "enjoyment" (happy), only 160 neutral, and we file enjoyment under calm | **Dropped from the locked test entirely (both test people).** Decided after seeing quarter 1, for data quality, not for the score: quarter 1 shown with and without it (PLAN.md). Not yet checked: whether the same labels hurt training (BhavVani is in training) | Open |

### Practice calls (made from clips)
| Challenge | What we did | Status |
|---|---|---|
| Clips are 3 s with one emotion; calls change mood | Practice calls: one person's clips joined into a call with a storyline | Fixed |
| **Timing shortcut**: every call's calm start lasted 15–25 s, so the model learned "distress comes at ~20 s" | Random 5–60 s start, distressed-then-calm storyline, retrained; the pattern is gone | Fixed |
| Could the joins between clips cause wrong readings? | Checked: wrong readings are spread evenly, not at joins | Checked: not a cause |
| Practice calls always open calm, which flatters any "compare with the first seconds" idea | "Starts distressed" test calls (distress from the first second) | Fixed for testing |
