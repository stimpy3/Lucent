# Lucent: Voice-Only Distress Detection for Debt Collections

Team ReBased · Agentic AI in BFSI Hackathon 2026 · Round 1 (submitted abstract)

## 1. Problem and domain

Debt Collections, Problem 1: Paralinguistic State Detection from Voice, Not Transcript. Pressuring a borrower in genuine hardship is a human and regulatory failure, so borrower safety should be provable in code, not expected from a model.

## 2. Understanding of the challenge

- Shortcut learning: on acted corpora, models exploit lexical, speaker-specific or recording-condition cues rather than emotion.
- Domain gap: models trained on studio English must generalise to noisy 8 kHz Indian calls.
- Quiet distress: distressed borrowers often slow down, sigh, or reply "haan ji" and accept any terms to end the call.
- Asymmetric cost: missed distress costs far more than a false alarm.

## 3. Proposed approach and agent architecture

Voice-only perception feeds a rule-based decision layer, exposed via an API to agentic collections loops.

**Perceive.** Borrower and agent audio arrive on separate channels; training audio is degraded to telephone quality (G.711/AMR-NB) and mixed with recorded street, crowd and household noise (MUSAN; no music or speech). Each window yields acoustic features, crying and sigh events from an audio tagger, and frozen WavLM embeddings.

**Reason.** Acoustic features are compared with the borrower's first 15–20 seconds, while parallel absolute features catch borrowers distressed from the outset. A causal GRU outputs arousal and valence (−1 to +1) every second and one of the brief's seven discrete states per turn. Three paths detect distress: the GRU; two of four cue groups (agitation, withdrawal, voice breakdown, non-verbal sounds) across two windows; or a red flag (crying, sudden calm after agitation, or no response to a direct question). Alerts require two of three windows, then stay latched. To limit lexical leakage, we retain emotion-rich, lexically poor WavLM layers and add an adversarial head.

**Decide and act.** A state machine, not the model, selects one of four actions. Once distress is detected, the safety latch makes escalation (pressure) actions unreachable, and human handoff to a trained hardship desk becomes the sole permitted action. Fuzz tests, including simulated model failure, check this in code. Low confidence or degraded audio also triggers human handoff.

## 4. Minimum viable scope

- Audio file or live microphone input; per-second arousal/valence track and a discrete state per turn.
- Distress alert with human handoff; actions: continue, slow down and empathise, offer restructuring, hand off.
- CCC and UAR on a speaker-independent held-out set, the content-invariance test, and a fairness breakdown.
- Demonstration: one streamed call including a matched-text pair.

## 5. Stretch ambitions

A commitment-credibility score (0–1) per promise-to-pay, trained on proxy outcomes (promise kept, complaint, abrupt call end) labelled as distant supervision, compared with a transcript-only baseline; computed post-call, hidden from agents, suppressed under distress. Then agent-side conduct monitoring and a second Indian language.

## 6. Expected impact

Borrowers face less pressure; lenders gain lower regulatory risk and an audit trail. A pilot would compare complaints per 1,000 calls, promise-kept rate and time from distress detection to human pickup against transcript-only triage.

## 7. Novelty and differentiation

Unlike the obvious baseline (a fine-tuned speech-emotion classifier with a fixed threshold):

- Three independent detection paths feed one safety latch, so no single failing path can cause pressure.
- Agreement ("haan ji") with withdrawal cues is treated as possible distress, not cooperation.
- Tired and distracted controls check that we detect distress, not low energy.
- Trained and tested on noisy phone-quality audio, not clean studio speech.
- Each borrower is judged against their own first seconds of speech, not a fixed threshold.
- Regional bias is tested: false alarms on calm Indian-accented speech from 19 states (Svarah).

## 8. Evaluation plan

**Data.** Training: RAVDESS, CREMA-D and CMU-MOSEI; requested: IEMOCAP, MSP-Podcast, DAIC-WOZ. Natural-speech testing uses held-out CMU-MOSEI and MSP-Podcast, plus Svarah for regional false alarms; CREMA-D and RAVDESS supply matched-text clips. Consented team-recorded calls (red flags, tired or distracted controls) serve only the demo and safety checks.

**Tests.** On unseen held-out speakers: CCC for arousal and valence, UAR for states, distress detection recall at a 5% false-alarm rate, fairness gaps by gender and age band, accuracy on clean audio versus 20 and 10 dB noise, and latency per update against 500 ms on a laptop CPU. Baselines: an eGeMAPS linear model, a text-only model, and ours without the adversarial head. Leakage is measured by a word probe and matched-text accuracy, where text-only models should approach chance. Targets: 100% human handoff on scripted red flags and 100% no-pressure compliance.

## 9. Responsible design

**Fairness:** a probe checks that outputs do not predict gender or age beyond chance. **Privacy:** no real customer data; borrowers are told AI assists the call; only derived scores are stored (DPDP Act). **Explainability:** every alert is logged with plain-language reasons. **Safety:** collectors never assess risk; a trained desk does. **Limitation:** public datasets cover acted emotion and interview distress, not collection calls, so call-level accuracy awaits a lender pilot.

## 10. Feasibility and risks

**Team experience from earlier projects:** an STT/TTS pipeline (Whisper, Sarvam); a live telephone AI agent on Exotel with streaming audio, resampling and latency optimisation; model fine-tuning (LoRA/PEFT); and full-stack web, mobile and cloud development. **Plan:** days 1–4 data and features, 5–8 GRU and safety latch, 9–11 evaluation and demonstration. **Risks and fallbacks:** late dataset access → weak labels; acted-to-real gap → telephone-quality augmentation; false alarms → human handoff.
