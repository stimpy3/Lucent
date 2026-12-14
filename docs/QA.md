# Answers for judges

Keep answers short and honest. **Lucent's outputs are estimates from the voice, not proof of what anyone feels.** When unsure, it hands off.

## States

**The brief lists 7 states; why 5?** The brief allows merging with documentation. No public data labels evasive or cooperative. Hesitation is a stress cue, and voice cues for deception are unreliable (Vrij et al. 2019), so evasive counts as stressed. Cooperation shows in how two speakers adapt to each other (Lee et al. 2018), which one voice cannot show, so it counts as calm.

**How do you detect stressed and resigned?** Rules against the borrower's own first seconds, because no dataset labels them. Stress raises pitch and loudness (PLOS ONE 2025 review) and sits at high energy, negative mood (Russell 1980). Resigned speech is lower and quieter (Laukka et al. 2011, real phone calls). Both are indicators only: they are shown with their reason and change no action (12 Dec). The thresholds are not tuned and we claim no accuracy for either.

**Angry or distressed?** Anger alone does not hand off; angry people can still be in control. It blocks pressure and slows the bot down.

## Voice and data

**Do you use the words?** No transcript is used. The brief asks for proof of this; the matched-text and text-only tests are still to be run.

**Isn't acted emotion unlike real borrowers?** Yes. It is a stand-in, and we expect a drop on real calls. Real call-level accuracy needs a lender pilot.

**Others report 90%+ on RAVDESS.** Random clip splits put the same actor in training and test. We split by person.

**Why no self-recorded training set?** We used public data. Same-sentence sets exist for Marathi and Bengali. Indian English is a stated gap.

**What about a borrower who is suffering but sounds calm?** If people cannot hear it, a voice-only system cannot reliably either. Listeners heard 56% of CREMA-D "sad/fear" clips as calm. This is a stated limit.

## Safety

**Is this agentic, or a classifier plus rules?** It perceives, reasons, decides and acts on its own: it changes the bot's behaviour and hands off. The safety decision is plain code on purpose. A model never decides whether to pressure a vulnerable person. A feedback loop that checks whether an action worked is not built.

**How do you prove no pressure after distress?** Every action passes through one gate (`lucent/latch.py`). Fuzz test: 100,000 made-up calls with missing, out-of-order and nonsense readings, 0 rule breaks. Five planted bugs were all caught.

**What if the model or audio fails?** The reading counts as unsure; two of three hand off. Any error inside the gate hands off. A dropped connection in the call desk hands off.

**Does the crying detector hand off?** Yes, for adult crying heard 2 spoken seconds in a row. It has not been checked on phone-quality audio or real calls.

**How was the threshold set?** On validation calls only. A false handoff costs a person's time; a miss costs harm.

**Isn't emotion AI on employees banned?** The EU bans it at work; India does not. Our collector tone flag is framed as an RBI conduct check, is advisory, and is currently scripted.

## Sources

Models and data
- emotion2vec: https://arxiv.org/abs/2312.15185
- WavLM, eGeMAPS comparison in noise (MERBench): https://arxiv.org/pdf/2401.03429
- audEERING dimensional emotion model (Wagner et al. 2023): https://arxiv.org/abs/2203.07378
- BhavVani: https://arxiv.org/abs/2406.08931

States
- Russell (1980), A circumplex model of affect. *J. Personality and Social Psychology* 39(6).
- Stress and acoustic correlates, review (PLOS ONE 2025): https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12289014/
- Pitch as a stress marker, meta-analysis: https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12531429/
- Speaker normalisation for stress (SIGDIAL 2010): https://cs.stanford.edu/~ssandeep/reports/SIGDIAL-10.pdf
- Laukka et al. (2011), irritation and resignation in phone speech. *Computer Speech & Language* 25.
- Vrij, Hartwig & Granhag (2019), Reading lies. *Annual Review of Psychology* 70.
- Lee et al. (2018), accommodation in cooperative tasks. *PLoS ONE* 13(8).

Real-world gap and method
- Real emergency calls: https://arxiv.org/abs/2110.14957
- Acted vs natural anger in service calls: https://aclanthology.org/2025.ranlp-1.61
- Cross-corpus study: https://arxiv.org/abs/2207.02104
- Prior shift from class weights: https://arxiv.org/abs/2010.11820
- Smoothing and thresholds in keyword spotting: https://arxiv.org/pdf/2111.10592

Collections and law
- RBI circular RBI/2022-23/108 on recovery agents (no calls before 8 a.m. or after 7 p.m., no intimidation).
- FCA FG21/1 (2021) on vulnerable customers.
- India's DPDP Act, 2023.
