# Lucent: Plan Changes and Things to Consider

> **Outdated on datasets (5 Dec 2026):** the dataset plan below is replaced by [docs/DATASETS.md](docs/DATASETS.md). CMU-MOSEI is dropped; BhavVani, OMG-Emotion and Rasa Tamil are added. The licence notes below are still useful.

Team ReBased · Perfios × Techfest IIT Bombay, Agentic AI in BFSI Hackathon 2026
Round 1 submitted 30 Nov 2026. Shortlist 4 Dec. Finals 15–18 Dec at IIT Bombay.

## 1. Arousal/valence labels without IEMOCAP or MSP-Podcast

- IEMOCAP and MSP-Podcast are the main datasets with real arousal/valence scores, but both need a licence **signed by a professor/college**. IEMOCAP also says: internal research only, no commercial use, and consult SAIL before publicly reporting results.
- **Plan B (free):** use **audEERING's pretrained arousal/valence/dominance model** on Hugging Face (`audeering/wav2vec2-large-robust-12-ft-emotion-msp-dim`, trained on MSP-Podcast) to auto-score our free datasets (RAVDESS, CREMA-D, CMU-MOSEI). Train our GRU on those scores.
  - Licence: **non-commercial only** (CC BY-NC-SA). Same grey area as other research datasets; fine for a student competition, don't ship it commercially.
  - Check its scores against a few clips by ear before trusting them.
- **Plan C:** map emotion categories to rough scores (angry = high arousal, negative valence; sad = low arousal, negative valence; etc.). This is the "weak labels" fallback in the abstract.
- If a professor's signature becomes possible, one signature can cover IEMOCAP and MSP-Podcast together.

## 2. Dataset status

| Dataset | Access | Use | Priority |
|---|---|---|---|
| RAVDESS | Free (Zenodo) | Training, matched-text test | Must |
| CREMA-D | Free (GitHub, ODbL) | Training, matched-text test | Must |
| CMU-MOSEI | Free (CMU SDK) | Training + natural-speech test | Must |
| Svarah | Free on Hugging Face after accepting terms (CC BY 4.0) | Regional false-alarm test (calm Indian-accented speech, 19 states) | Should |
| MUSAN (noise only) | Free | Background noise augmentation and noise tests (no music or speech) | Must |
| IEMOCAP | Form + professor signature | Arousal/valence labels | Nice |
| MSP-Podcast | Institution-signed licence | Arousal/valence labels, natural test | Nice |
| DAIC-WOZ | EULA, academic email, manual approval | Clinical (depression) distress | Nice |
| Switchboard | Paid (LDC) | Skip | Skip |

### Licence check: commercial use allowed? (checked 30 Nov 2026)

| Dataset / model | Licence | Commercial use? | Notes |
|---|---|---|---|
| CREMA-D | Open Database License (ODbL 1.0) | ✅ Yes | Attribution + share-alike on derived databases |
| MUSAN | CC BY 4.0 | ✅ Yes | Authors only included content that allows commercial use |
| Svarah | CC BY 4.0 | ✅ Yes | Accept terms on Hugging Face to download |
| RAVDESS | CC BY-NC-SA 4.0 | ❌ No (free) | Commercial licence can be bought (ravdess@gmail.com) |
| audEERING A/V/D model | CC BY-NC-SA 4.0 | ❌ No (free) | "Research purpose only"; commercial = paid devAIce licence |
| IEMOCAP | USC release form | ❌ No | Internal research only; professor signature; consult SAIL before public results |
| DAIC-WOZ | USC ICT EULA | ❌ No | Non-commercial research only; academic email; manual approval |
| MSP-Podcast | Academic licence (free) / commercial licence (paid) | ❌ Free version no | Institution-signed |
| CMU-MOSEI | SDK code MIT; underlying YouTube video rights separate | ⚠️ Unclear | Fine for research; don't redistribute audio |
| WavLM | Microsoft (unilm repo) | ⚠️ Verify before any product use | Check licence file in github.com/microsoft/unilm |

**What this means:** a student hackathon entry is non-commercial research, so all of the above are OK to use if each licence is respected. Only CREMA-D, MUSAN and Svarah would also be safe if Lucent ever became a real product; the rest would need commercial licences or replacing.

Rules for every licensed dataset: never put data or trained-on-licensed-data weights in the public repo; cite each dataset in the finals report.

## 3. Team-recorded calls

- Only for the **demo and safety checks**. Never for training, and never claim accuracy from them (they are scripted).
- Record: calm, agitated, quiet "haan ji" agreement, crying, silence, tired/distracted.
- Use them for the 100% red-flag handoff and no-pressure checks.

## 4. Things the judges may ask

> Moved and expanded in [docs/JUDGE_QA.md](docs/JUDGE_QA.md) (6 Dec 2026). That file wins.

- "Is this agentic?" → perceive, reason, decide, act; AI perceives, plain code decides (by design, for vulnerable borrowers).
- "How do you know it works on real borrowers?" → public data covers acted emotion and interview distress, not collection calls; call-level accuracy needs a lender pilot.
- "Why a 5% false-alarm rate?" → a fixed, strict operating point for fair comparison; can relax to 10–15% since a false alarm only costs a human handoff.
- "Complaints per 1,000 calls?" → a rate the lender measures in a pilot, not us.

## 5. Open items

- Diagram doesn't yet show: crying/sigh audio tagger, adversarial head, low-confidence → human handoff.
- Ask in the Techfest Doubt section if unsure about research-only dataset licences.
