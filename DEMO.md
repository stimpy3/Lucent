# Lucent: demo rules and plan

Read this before building, recording or presenting any demo, demo video or slides.
Finals: 15–18 Dec 2026, IIT Bombay. 20 minutes for presentation and live demo, then 5 minutes of Q&A.

## Rules: what may be played or shown

- **Never play BhavVani clips** in the live demo, demo video, slides or any recording.
  - Why: BhavVani's licence (signed 5 Dec 2026) says speakers' identities must be protected, the data may not be given to third parties, and use is non-commercial research only. Playing a clip to judges, Perfios or an audience exposes a real person's voice and shares part of the data.
  - Use BhavVani only inside training and testing. Report its numbers, never its audio.
- **Never play OMG-Emotion clips** in the demo or video.
  - Why: the audio was cut from other people's YouTube videos. It is for private research testing only and is not ours to broadcast.
- **Never play Nonspeech7k clips** (crying/screaming). Why: non-commercial licence, and the clips come from other people's freesound and YouTube uploads.
- **Never play EmoTa clips** (Tamil). Why: its licence (signed 6 Dec 2026) forbids redistributing or publicly sharing the data. Report its numbers only.
- **Never put any dataset audio, or model weights trained on it, on GitHub.** The `data/` folder is git-ignored; keep it that way.
- **The team does not record datasets** (decided 6 Dec). Exception (7 Dec): Sohan records the "haan ji" matched pair in Hindi, English and Marathi for the **demo only** (see CHECKLIST Day 9). One speaker, acted: never used for training or accuracy claims. Other audio people hear comes from:
  - **MaSERC (Marathi), SUBESCO (Bengali), Indian Emotional Speech Corpus (Indian English)**: CC BY 4.0, so they may be played. Show the dataset name and authors on screen while playing.
  - The **matched-text pair** for the brief: MaSERC's "तू खरंच असं केलंस" in two emotions, or a SUBESCO sentence.
  - **Basis Global Emotions (Hindi)**: may be played as short excerpts only: each clip ≤30 s, ≤5 min in total per presentation or video, credit "Basis Global Emotions (Basis AI)" on screen, never say or show anything that identifies the speaker. Good for a Hindi matched pair: one speaker reads the same line neutral, then sad.
  - Synthetic voices: tried 7 Dec (Indic Parler-TTS) and **dropped**; emotions were not distinguishable. Do not use them for the matched pair.
- **RAVDESS, CREMA-D, Svarah, Rasa**: avoid playing them. If one is truly needed, credit it on screen. RAVDESS is non-commercial only.
- **Cite every dataset** in the report and on a credits slide.

## What the brief requires the demo to show (Problem 1)

- Play or stream at least one call.
- Include one matched-text pair: the same words in two different emotions.
- Show the arousal/valence track, alerts and recommended action updating in real time.
- Include an ethics and fairness note on how distress-to-handoff is enforced in code.
- Bring a demo video of at most 3 minutes as a backup if the live demo fails.

## Demo story

1. A calm call proceeds normally; escalation actions are available.
2. The borrower says "haan ji" in a withdrawn voice (matched pair with a cooperative "haan ji").
3. Lucent raises a distress alert and shows its reasons in plain language.
4. The latch locks out the escalation actions ("push for payment today", "warn about consequences"; shown greyed out) and hands off to a human.
5. The collector tone monitor flags an aggressive collector line.

## Before going on stage

- Read [docs/JUDGE_QA.md](docs/JUDGE_QA.md): ready answers for the Q&A.
- Demo runs offline on a laptop CPU (no internet assumed at the venue).
- Backup video tested and on two devices.
- Consent forms for every recorded voice in the folder.
- Results table: one row per success metric; anything skipped says "not attempted".
