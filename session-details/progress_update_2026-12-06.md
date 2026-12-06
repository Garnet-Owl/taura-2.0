## Status
Milestone 3 corpus complete (66 books, 3,003 synthetic pairs). Published models unchanged.

## Next Work
Real new data (more books or public Kikuyu text) is the only lever left; distillation, back-translation, regularisation and decoding tweaks (N10-N16) all failed to beat N8/N9. Refresh HF models after 4 more books.

## Blockers
None.

## Update: N16
- N16 (Kaggle `jameswanjiku/taura-marian-distil-rt`, held-out, 3,489 val): En->Ki distilled + round-trip-filtered (13,382 of 26,761 kept) 26.93 BLEU / 54.95 chrF vs N8 26.99 / 54.88. Ki->En round-trip variant 35.89 / 54.63 vs 41.55 / 57.97. No gain; not added to README table (latest-3 rule keeps shipped-model rows).
