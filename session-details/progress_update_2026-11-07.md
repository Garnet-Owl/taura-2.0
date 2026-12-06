# Taura 2.0 - Progress Update (2026-11-07)

## Overall Status
Milestone 3 corpus complete (66 books); still in quality control. Training text is now cleaned in `scripts/prepare_dataset.py` (27,628 / 3,489 / 3,360 split).

## Latest Metrics
- N7 (Kaggle `jameswanjiku/taura-marian-clean`, held-out, 3,489 val): Ki->En 41.20 BLEU / 57.87 chrF, En->Ki 26.72 / 54.73. Same as N6 within noise; published models not refreshed.
- FastText not yet retrained on the cleaned split (last: Run 34, 35.13 / 38.35 BLEU on the older val).

## Next Work
FastText retrain on the cleaned split; synthetic data batches; En->Ki Marian improvement.

## Blockers
None.

## Update: N8
- N8 (Kaggle `jameswanjiku/taura-marian-synth`, dataset `jameswanjiku/taura-splits-20261107-synth`, held-out, 3,489 val): Ki->En 41.55 BLEU / 57.97 chrF, En->Ki 26.99 / 54.88. Train = cleaned split + 1,231 synthetic pairs (conf >= 0.5). +0.35 / +0.27 BLEU vs N7: noise; published models not refreshed.

## Update: F36
- F36 (Kaggle `jameswanjiku/taura-fasttext-run36`, held-out, 3,489 val): FastText retrieval Ki->En 36.26 BLEU / 52.21 chrF, En->Ki 36.64 / 57.73. Word-by-word ~1 BLEU. Published FastText not refreshed.

## Update: N9
- N9 (Kaggle `jameswanjiku/taura-marian-enki20`, En->Ki only, 20 epochs, 3,489 val): 27.15 BLEU / 54.90 chrF vs N8 26.99 / 54.88. Noise; published models not refreshed.

## Update: N10
- N10 (Kaggle `jameswanjiku/taura-marian-bt`, 3,489 val): 20,000 back-translated pairs hurt Ki->En (35.27 / 54.31 vs N8 41.55 / 57.97). En->Ki control 26.82 / 54.94. Back-translation with the current En->Ki model is rejected; published models not refreshed.

## Update: N11
- N11 (Kaggle `jameswanjiku/taura-nllb-enki`, En->Ki only, NLLB-200-distilled-600M, 3 epochs, 3,489 val): 29.08 BLEU / 56.97 chrF vs N8 26.99 / 54.88. CT2 int8 631 MB, ~2.1 s/sentence on 4 CPU threads (beam 4): too slow/large to ship. Not published.

## Update: N12
- N12 (CPU only, N11 CT2 int8 model, 40 random val sentences, 4 threads): greedy 1.44 s/sentence (24.25 BLEU on the sample), beam 2 2.14 s, beam 4 2.21 s. Lower beam does not make NLLB-600M shippable; distillation into Marian is still the open path. No model published.

## Update: N13
- N13 (Kaggle `jameswanjiku/taura-marian-distil`, En->Ki only, 3,489 val): Marian trained on train + 26,751 NLLB-distilled pairs: 26.71 BLEU / 54.77 chrF vs N9 27.15 / 54.90, N8 26.99 / 54.88. No gain; distillation of N11 into Marian is rejected as run (no round-trip filter). Not published.

## Update: N14
- N14 (Kaggle `jameswanjiku/taura-marian-ls`, 3,489 val): label smoothing 0.1 + dropout 0.2/0.1/0.1, 12 epochs. Ki->En 35.45 BLEU / 54.52 chrF vs N8 41.55 / 57.97: worse, rejected. En->Ki OOM (fp32 logits in custom loss), not rerun. Not published.

## Update: N15
- N15 (CPU only, published CT2 int8 En->Ki model, 300 random val sentences, 4 threads): beam 4 53.53 BLEU / 186 ms per sentence (baseline); beam 1 51.54 / 80 ms; beam 8 53.87 / 386 ms; beam 4 + length penalty 1.4 53.41 / 147 ms; beam 4 + repetition penalty 1.1 48.77 / 145 ms. The published model was trained on train+val+test, so absolute scores are inflated and only the comparison between settings is meaningful. Decoding settings give no real gain; beam 4 stays. Not a held-out score; README table unchanged.

## Update: N16
- N16 (Kaggle `jameswanjiku/taura-marian-distil-f`, En->Ki only, 3,489 val): Marian trained on train + 6,255 NLLB-distilled pairs kept by round-trip chrF filter: 26.78 BLEU / 54.82 chrF vs N9 27.15 / 54.90, N8 26.99 / 54.88. No gain; filtered distillation rejected like N13. Not published; README table unchanged. Sibling kernel `jameswanjiku/taura-marian-distil-rt` was still RUNNING at the time of this note.

## Update: N17
- N17 (Kaggle `jameswanjiku/taura-marian-distil-rt`, 3,489 val): round-trip filter using a Ki->En model (35.89 BLEU / 54.63 chrF) kept 13,382 of 26,761 NLLB-distilled pairs; En->Ki Marian trained on train + kept pairs: 26.93 BLEU / 54.95 chrF vs N9 27.15 / 54.90, N8 26.99 / 54.88. Within noise; distillation line closed, nothing published, README table unchanged.

## Update: Next work plan and new data survey (2026-12-06)
Planned model experiment (owner-approved, not started): **pruned NLLB-600M for En->Ki.** N11 (full NLLB-600M) beat Marian by about 2 BLEU (29.08 vs 26.99) but is 631 MB and 1.4-2.2 s per sentence on CPU. Trim the shared vocabulary to the tokens that occur in the Kikuyu and English training text, fine-tune on the Kaggle GPU (Adafactor + gradient checkpointing), export to CT2 int8, and report held-out BLEU/chrF, CPU latency and size. Ship only if it is close to Marian's size/latency and clearly better on validation.

New data survey (checked on the Hub; nothing downloaded into the repo yet):
- **CGIAR/KikuyuEnglish_translation** (Apache-2.0, ungated, one xlsx, ~3,850 English-Kikuyu pairs on coffee, dairy, poultry, potato, banana, mango, cabbage, avocado). Human-written, new domain, redistributable. Candidate to add (check overlap with `data/parallel` and the splits, keep attribution). A copy exists as DigiGreen/KikuyuEnglish_translation (gated).
- **michsethowusu/english-gikuyu_sentence-pairs_mt560** (94,242 pairs, tagged CC BY 4.0, zero text overlap with our corpus). The content is Watch Tower (Jehovah's Witnesses) publication text from OPUS MT560. The Hub licence tag cannot grant rights the uploader does not hold, The owner decided (2026-12-06) to use it anyway and to sort out permission with the rightsholder themselves. **Owner-approved: add it as training data** (never as validation/test), and record its source and the licence caveat in README.
- **NjeriKahoro/kikuyu-english-multilingual-text** (5,538 pairs, no licence stated; web comments, news, and likely machine-translated sentences). Not usable without a licence.
- **African-Languages-Lab/multi-open** (english-kikuyu, ~380k rows claimed, licence "other", gated). Source and licence unclear. Not usable until verified.
- Not yet checked: Kikuyu Wikipedia/Wiktionary dumps (CC BY-SA, monolingual, useful for back-translation or LM data), Common Voice Kikuyu text prompts, FLORES-200 / NLLB seed (evaluation only), Gikuyu archive project (github.com/Kiruri-oss/archive), Kikuyu-Swahili repo (starnleymbote, MIT).

Correction and decision (2026-12-06): CGIAR/KikuyuEnglish_translation is already in `data/parallel/agriculture` (3,851 of 3,852 rows match), so it is not new. Owner decision: use licence-unclear sources for training but never copy them into the repo; keep links only. Implemented as `scripts/fetch_external_data.py` (downloads MT560 94,239 and Njeri 5,538 new pairs into git-ignored `data/external/*.csv`, deduped against `data/parallel`). Not yet wired into training; African-Languages-Lab/multi-open is gated (HTTP 401) and needs a Hub token or owner access. Njeri text is noisy web comments, so check quality before training on it.

Update: access to African-Languages-Lab/multi-open was granted after the owner raised the token permissions. 380,000 rows, but very noisy (322k repeated Kikuyu sentences, many misaligned, score 10 on 183k). Kept score >= 9, unique both sides, token ratio 0.6-2.5: 23,631 pairs in `data/external/multi-open.csv`. External total: mt560 94,239 + multi-open 23,631 + njeri 5,538. Quality unverified; compare Marian with and without them on validation.

## Update: licence check and N18 status (2026-12-06, later)
- Checked KevinKibe/kikuyu-sentence-pairs (420 pairs), charagu-eric/kikuyu_train (small), Anv-ke/kikuyu (audio, gated, 214 GB) and michsethowusu/kikuyu-swahili_sentence-pairs (Swahili): none declares a licence, so none is used. Kikuyu Wikipedia dump not yet checked (CC BY-SA, monolingual).
- N18 kernel `jameswanjiku/taura-marian-ext` exists (dataset `jameswanjiku/taura-splits-20261206-ext`) and was still QUEUED at 2026-12-06 ~10:15 UTC. No result yet.

## Update: N18 result (2026-12-06)
- N18 (Kaggle `jameswanjiku/taura-marian-ext`, dataset `jameswanjiku/taura-splits-20261206-ext`, 3,489 val): Marian trained on train (28,859 incl. synthetic) + 123,397 external pairs (MT560, Njeri, multi-open; detokenised punctuation, before hyphen/length cleaning), 3 epochs. Ki->En 38.87 BLEU / 56.75 chrF vs N8 41.55 / 57.97; En->Ki 25.26 / 53.50 vs N8 26.99 / 54.88. Both directions about 1.7 to 2.7 BLEU worse. Likely cause: the external text is mostly publication and web-comment style, the held-out set is Bible-heavy, and with 3 epochs the 5x larger external share dilutes the Bible domain. Rejected as run; published models not refreshed, README table unchanged.
- Size and CPU latency (CT2 int8, 4 threads, beam 4, one sentence at a time, 100 val sentences, shared container): 78 MB per direction; 1.2 s (Ki->En) and 1.7 s (En->Ki) per sentence, measured while other work ran, so treat as an upper bound.
- Next idea: use external data only as a pretraining stage then finish on train alone, or upweight Bible pairs; Njeri ablation is lower priority now. N19 (cleaned external pairs: hyphens, length filter) can reuse the same kernel.

## Update: next plan, big teacher on a rented A40 (2026-12-06)
- Owner decision: rent a RunPod A40 (about 20 USD budget), fine-tune NLLB-200 3.3B on the corpus (external data first, then Bible-heavy train only), and if it clearly beats the small models, use it as a teacher to train a small CPU model on filtered translations. Generic 7B LLMs are comparison-only because they cannot meet the CPU requirement. Needs `RUNPOD_API_KEY` in the environment; details in the latest handoff.
