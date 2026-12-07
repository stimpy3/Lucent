# How others build emotion detection, and what Lucent takes from it

Research done 7 Dec 2026 (web search of papers, benchmarks, GitHub, vendors, law). Numbers are as the sources report them; check the paper before quoting one on a slide.

## The 12 lessons, short

| # | What others found | What it means for Lucent | Status |
|---|---|---|---|
| 1 | Many GitHub/student projects report 90%+ on RAVDESS because they **split randomly**, so the same actor is in train and test and the model learns the voice, not the emotion. Done properly (new speakers), a RAVDESS model scored 46% on 8 classes. | Our split keeps every person in one set only, so 0.78 is the honest kind of number. Say this to judges: "our number is lower than GitHub projects because we don't cheat." | ✅ done |
| 2 | Models trained on **acted** speech drop a lot on **real** speech. Same model: 63% on acted (IEMOCAP) vs 45.6% on real emergency calls (4 classes). | Expect a drop on OMG-Emotion (real speech) on 11 Dec. Present it as a known gap, not a surprise. | plan |
| 3 | On real, natural speech the best 2024 challenge system scored only ~36% (8 classes, MSP-Podcast). **Coarse tasks** (upset vs not) work much better than fine labels. | Our choice of 3 trained states + rules is right. The handoff depends on "distressed or not", the most reliable kind of decision. | ✅ fits |
| 4 | Wake-word systems ("Hey Siri") face our exact problem: a jumpy score that must fire rarely and correctly. They **smooth scores over a window, then threshold**, and tune to a **fixed false-alarm rate** (e.g. 1 per hour), then report misses at that rate. | Use the same recipe tomorrow. Also report **false handoffs per hour of calm talk**, a number a lender understands. | Day 4 |
| 5 | **Personal baseline** helps: normalising by each speaker's own neutral speech raised accuracy 69.8% → 72.8% (Rahman & Busso 2012); per-speaker adaptation gave up to 13.5% relative gain on mood (Sridhar & Busso). | Supports the first 15–20 s baseline and the stressed rule. | Day 4 |
| 6 | Transformer models (like WavLM) are **fair across men vs women but not across individual speakers**: some people are always read wrong (Wagner et al. 2023). | In the locked test, report the spread per person, not only the average. The personal baseline is our answer. | Day 7 |
| 7 | WavLM beats hand-made features (eGeMAPS) in noise (53% vs 44% at 5 dB in one benchmark), but eGeMAPS **drops less** when noise is added. | Tomorrow's eGeMAPS baseline should show the same: lower score, flatter noise curve. If WavLM doesn't win, something is wrong. | Day 4 |
| 8 | Models secretly use **the words**: part of their mood (valence) accuracy comes from what is said, not how (Wagner 2023; Derington et al.). | Our matched-text pair (same sentence, different voice) is exactly the test for this shortcut. A strong demo point. | Day 6 |
| 9 | **Humans disagree** on emotion: one 2025 benchmark found very low agreement between raters (Cronbach's α 0.14) on fine-grained labels. | Never claim "detects emotion like a human"; claim "flags likely distress, a human decides". The handoff design already does this. | ✅ fits |
| 10 | Real deployments exist but evidence is thin: a crisis-hotline study (164 real calls, 8 kHz phone audio) reached 75% accuracy on high vs low risk; an addiction-helpline prototype; Cogito (call centres) publishes only company-reported results. Vendors selling "vulnerability detection" for debt collection show no independent accuracy. | Our honest evaluation (locked test, false alarms, missed targets) is itself a differentiator vs vendors. | ✅ fits |
| 11 | **Law (EU AI Act):** reading **customers'** emotions in a call centre is "high-risk" (allowed, heavily regulated). Reading **employees'** emotions at work is **banned** in the EU (except medical/safety). | Our **collector tone monitor** reads the employee's voice. In India there's no such ban (check the DPDP Act 2023), but frame it as checking **RBI conduct rules** (no aggression, no threats), not the collector's emotions, and keep it advisory. Judge question ready. | to JUDGE_QA |
| 12 | Strong ready-made alternatives exist: **emotion2vec** (emotion-specific pretraining, beats general models with just a linear layer), the audEERING model we already use, SpeechBrain recipes. | No time to switch now. Mention it as future work: "swap WavLM for emotion2vec". | note only |

## What other projects usually get wrong (and we avoid)

| Common mistake | Ours |
|---|---|
| Random split (speaker leakage) | Speaker split, test set locked (docs/splits.md) |
| Only clean studio audio | Phone codecs + noise copies (`scripts/phone_sim.py`) |
| Report accuracy only | UAR, per-class recall, flips/min, false handoffs, delay |
| Tune on the test set | Validation only; test opened once on 11 Dec |
| One clip = one answer | Live, second-by-second over a whole call, with a latch |
| One run, best seed | 3 seeds per setting (docs/runs.md) |
| No safety story | Latch in code, fuzz-tested (100,000 calls, 0 rule breaks) |

## What I could not find

- **Forum discussions** (Reddit etc.): the searches returned no useful threads, only papers and vendor blogs. Practitioner view in the papers: the hard part is real, noisy audio, not the model.
- **A study of emotion detection on Indian debt-collection calls**: none found. Closest: Hindi SER (BhavVani paper, ~8% gain on unseen speakers with their model), cross-corpus Indian languages (Hindi 58.8%, Telugu 69.8%, Kannada 45.5%).
- **eGeMAPS vs WavLM on phone codecs specifically**: none found; our own comparison will be new.

## Sources

Real-world / calls
- Deschamps-Berger et al. 2021, real emergency calls (CEMO): https://arxiv.org/abs/2110.14957
- Addiction helpline real-time SER (ACM): https://dl.acm.org/doi/full/10.1145/3777490.3777495
- Negative emotion in customer support (WASSA 2026): https://aclanthology.org/2026.wassa-1.19.pdf
- Crisis hotline suicide risk from voice (JMIR 2025): https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12038290/
- Acted vs natural, anger in customer calls (RANLP 2025): https://aclanthology.org/2025.ranlp-1.61
- Cross-corpus study (Milner et al. 2022): https://arxiv.org/abs/2207.02104
- Cogito (company-reported): https://news.mit.edu/2016/startup-cogito-voice-analytics-call-centers-ptsd-0120 , https://www.technologyreview.com/2017/01/31/154294/socially-sensitive-ai-software-coaches-call-center-workers/

Benchmarks and models
- EmoBox (32 datasets, 14 languages): https://arxiv.org/abs/2406.07162 , https://github.com/emo-box/EmoBox
- EMO-SUPERB: https://arxiv.org/abs/2402.13018
- Odyssey 2024 challenge (natural speech): https://www.isca-archive.org/odyssey_2024/goncalves24_odyssey.html , 1st place: https://arxiv.org/html/2405.20064v1
- Wagner et al. 2023, transformers, valence, fairness (audEERING model): https://arxiv.org/abs/2203.07378
- emotion2vec: https://arxiv.org/abs/2312.15185 (code: github.com/ddlBoJack/emotion2vec)
- MERBench (noise, eGeMAPS vs WavLM): https://arxiv.org/pdf/2401.03429
- SpeechBrain IEMOCAP model: https://huggingface.co/speechbrain/emotion-recognition-wav2vec2-IEMOCAP
- EmoNet-Voice (rater agreement): https://arxiv.org/pdf/2506.09827

Pitfalls and testing
- Speaker leakage / what models learn: https://arxiv.org/pdf/2610.33952 , https://neurips.cc/virtual/2026/180626
- Honest RAVDESS model (46%, unseen speakers): https://huggingface.co/srinathlaka/speech-emotion-recognition
- Testing correctness, fairness, robustness (Derington et al.): https://arxiv.org/abs/2312.06270

Personal baseline
- Speaker normalisation for SSL SER: https://arxiv.org/abs/2202.01252
- Rahman & Busso 2012: https://msp.utdallas.edu/publications/Rahman_2012.pdf

Smoothing and false alarms
- Keyword spotting overview: https://arxiv.org/pdf/2111.10592
- Max-pooling LSTM KWS (smoothing window, lockout): https://arxiv.org/pdf/1705.02411
- Kalman smoothing for SER (2026): https://arxiv.org/abs/2601.18908

Hindi / Indian
- BhavVani / CAMuLeNet: https://arxiv.org/abs/2406.08931
- Cross-corpus Indian SER (IIETA 2024): https://iieta.org/journals/ria/paper/10.18280/ria.380318

Law
- EU AI Act, workplace emotion recognition ban: https://fpf.org/blog/red-lines-under-eu- , https://cms.law/en/gbr/legal-updates/eu-commission-issues-guidelines-on-prohibited-ai-practices-part-ii
- Customer emotion AI is high-risk (dates disputed between sources; check the official text): https://www.cxtoday.com/contact-center/contact-center-emotion-ai-eu-rules/
