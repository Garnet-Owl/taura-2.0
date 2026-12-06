# Changelog

Short history of what changed and why it matters. Detailed technical notes
belong in handoffs, tests, and code comments.

## 2026-10-31 - Fix translation 503s caused by a stale model run
- The server was picking its model folder by most-recent timestamp, which chose leftover, incomplete run folders (one from an aborted CPU retrain, others from an old partial restore) that were missing the actual model files. Every translate request returned 503.
- Removed the 11 incomplete run folders and changed the model-picking logic to skip any run folder that isn't fully trained, so this can't recur. Translation works again on both the retrieval and neural methods.

## 2026-08-29 - Keep Exodus/Isaiah data, drop local algorithm changes
- Rebuilt the local branch on top of remote `main`: the remote's FastText + Procrustes retrieval stack is kept as-is, and the local NLLB/BM25 rewrite is set aside (preserved on the `backup/local-26-commits` branch and the `pre-reset-2026-08-29` tag).
- Carried over only the corpus work: Exodus (1,213 pairs) and Isaiah (1,292 pairs) aligned CSVs, their extractors, the page-number bleed fixes in the base parser, and the parser tests. Corpus is now 19,255 pairs; retraining on the expanded corpus is still pending.

## 2026-06-23 - Swahili NLP Improvements and Galatians Extraction
- Implemented Swahili NLP techniques (parallel proper-noun anchors and Morfessor diagnostics) resulting in a massive improvement to retrieval BLEU (from ~5 to ~21).
- Added the Galatians extractor and aligned corpus with 149 validated verse pairs.

## 2026-06-23 - Planning and Tracking Cleanup
- Reworked planning docs so `MASTER_PLAN.md` explains milestones, progress updates show milestone status, and this changelog stays short.
- Updated agent instructions so future changelog entries use 1-2 plain-language bullets instead of long technical task lists.

## 2026-06-23 - Bible Corpus Extraction
- Improved Bible extraction reliability by fixing page-boundary truncation, header bleed, section-heading noise, and verse alignment issues.
- Added validated aligned corpora for Matthew, Mark, Luke, John, Acts, Romans, and 1 Corinthians; the test suite reached 70 passing tests.
- Added the 2 Corinthians extractor and aligned corpus with 257 validated verse pairs for the next corpus rebuild.

## 2026-06-23 - Agriculture Data, Recursive Loading, and Morfessor
- Added 3,852 agriculture sentence pairs (coffee, dairy, poultry, potato, banana, mango, cabbage, avocado) to `data/parallel/agriculture/` — total corpus grows from 5,911 to 9,763 pairs.
- Data loading is now recursive: adding a new sub-folder under `data/parallel/` is all that's needed to include a new source.
- FastText n-gram range tightened to minn=2/maxn=7 to better capture Kikuyu's short agglutinative prefixes.
- Morfessor unsupervised morphological segmentation applied to Kikuyu before FastText training, splitting verb prefixes into separate tokens for cleaner morpheme-level embeddings.

## 2026-06-23 - Training Run Data Versioning
- Monolingual training text files are now written into each run's directory (e.g. `models/run_*/train.kikuyu`) instead of overwriting `data/monolingual/`, so every training experiment is fully reproducible.

## 2026-06-23 - Ruff Config Upgrade
- Broadened linting coverage with bugbear, isort, and non-top-level import detection; preprocessing files are excluded so hand-tuned regex patterns are never touched.

## 2026-06-23 - Hybrid Alignment and Test Coverage
- Training now uses three anchor sources for Procrustes alignment: parallel sentence embeddings, seed dictionary word pairs, and identical-string vocabulary pairs — combining sentence-level precision with vocabulary-level breadth.
- Updated and expanded unit tests to cover CSV loading, retrieval accuracy (Top-1/Top-5/MRR), and metrics merging; all 78 tests pass.

## 2026-06-23 - Baseline Quality Check
- Re-ran offline evaluation after corpus improvements and recorded better baseline BLEU scores: 5.34 for Kikuyu to English and 4.91 for English to Kikuyu.

## 2026-06-23 - Ephesians and Philippians Extraction
- Added the Ephesians and Philippians extractors and aligned corpus with 155 and 104 validated verse pairs respectively.

## 2026-06-23 - Colossians and 1 Thessalonians Extraction
- Added the Colossians and 1 Thessalonians extractors and aligned corpus with 95 and 89 validated verse pairs respectively.

## 2026-06-23 - Psalms Extraction
- Shifted extraction strategy to prioritize the largest Bible books first. Added the Psalms extractor, producing a massive aligned corpus addition with 2,461 validated verse pairs.

## 2026-06-23 - Genesis, Proverbs, and Ecclesiastes Extraction
- Extracted and aligned three more large books: Genesis (1,533 verses), Proverbs (915 verses), and Ecclesiastes (222 verses), increasing total parallel sentences by 2,670 pairs.

## 2026-06-23 - Jeremiah Extraction
- Extracted and aligned Jeremiah (1,364 verses) continuing the strategy of prioritizing the largest books to maximize corpus size.

## 2026-10-17 - Evaluation Memory Fix
- Fixed training evaluation crashing on small machines: the validation step no longer starts one multi-gigabyte model copy per CPU core when there are only 100 sentences to embed.

## 2026-10-17 - Run 8 Evaluation (Exodus + Isaiah)
- Retrained on 19,255 pairs and recorded Run 8 in the README. Scores dipped versus Run 7, but a second identical retrain swung by up to 6 BLEU, so the dip is within run-to-run noise on the small 100-sentence validation set.

## 2026-10-17 - Numbers Extraction
- Extracted and aligned Numbers (1,288 verse pairs, zero missing and zero empty on both sides), bringing the Bible corpus to 21 books and the parallel corpus to 20,543 pairs. Not yet retrained, so it is not reflected in the metrics.

## 2026-10-18 - Run 9 Evaluation (Numbers)
- Retrained twice on the 20,643-pair corpus including Numbers and recorded the average in the README (Ki to En 32.92 BLEU, En to Ki 35.58); the vocabulary alignment grew to about 8,320 matched words, and the two runs differed by up to 5.5 BLEU, confirming how noisy the 100-sentence check is.

## 2026-10-18 - Ezekiel Extraction
- Extracted and aligned Ezekiel (1,273 verse pairs, zero missing and zero empty on both sides), bringing the Bible corpus to 22 books. Not yet retrained, so it is not reflected in the metrics.

## 2026-10-18 - Job Extraction
- Extracted and aligned Job (1,070 verse pairs, zero missing and zero empty on both sides), bringing the Bible corpus to 23 books. Not yet retrained, so it is not reflected in the metrics.

## 2026-10-18 - Run 10 Evaluation (Ezekiel)
- Retrained twice on 21,916 pairs including Ezekiel and recorded the average in the README (Ki to En 32.20 BLEU, En to Ki 39.04); the vocabulary alignment grew to 8,533 matched words, and the two runs again differed by several BLEU, so small changes are not meaningful.

## 2026-10-18 - Run 11 Evaluation (Job)
- Retrained twice on 22,986 pairs including Job and recorded the average in the README (Ki to En 32.88 BLEU, En to Ki 37.88); the vocabulary alignment grew to about 8,680 matched words, and the two runs differed by over 4 BLEU, so the small En to Ki dip is noise rather than a regression.

## 2026-10-18 - Deuteronomy Extraction
- Extracted and aligned Deuteronomy (959 verse pairs, zero missing and zero empty on both sides), bringing the Bible corpus to 24 books. Not yet retrained, so it is not reflected in the metrics.

## 2026-10-18 - Run 12 Evaluation (Deuteronomy)
- Retrained twice on 23,945 pairs including Deuteronomy and recorded the average in the README (Ki to En 35.99 BLEU, En to Ki 33.49); English to Kikuyu dipped from Run 11, but the two runs differed by 4.4 BLEU, so this is most likely noise and is flagged for watching.

## 2026-10-18 - 1 Chronicles Extraction
- Extracted and aligned 1 Chronicles (942 verse pairs, zero missing and zero empty on both sides), bringing the Bible corpus to 25 books. Not yet retrained, so it is not reflected in the metrics.

## 2026-10-18 - Run 13 Evaluation (1 Chronicles)
- Retrained twice on 24,887 pairs including 1 Chronicles and recorded the average in the README (Ki to En 34.38 BLEU, En to Ki 35.94); English to Kikuyu recovered from the Run 12 dip, but the two runs differed by 6 to 8 BLEU, so the movement is noise.

## 2026-10-18 - Leviticus Extraction
- Extracted and aligned Leviticus (859 verse pairs, zero missing and zero empty on both sides), bringing the Bible corpus to 26 books. Not yet retrained, so it is not reflected in the metrics.

## 2026-10-18 - 2 Chronicles Extraction
- Extracted and aligned 2 Chronicles (822 verse pairs, zero missing and zero empty on both sides), bringing the Bible corpus to 27 books; numbers written inside verses (such as 3,600) no longer get mistaken for verse markers. Not yet retrained, so it is not reflected in the metrics.

## 2026-10-18 - Run 14 Evaluation (Leviticus)
- Retrained twice on 25,746 pairs including Leviticus and recorded the average in the README (Ki to En 32.13 BLEU, En to Ki 31.37); both directions are lower than Run 13, but the two runs differed by up to 17 BLEU on identical data, so this is most likely noise rather than a real regression

## 2026-10-18 - Agent Instructions
- Added owner authorisations to CLAUDE.md and AGENTS.md: agents may try better methods, grow the corpus with verified data, and use free GPU providers such as Kaggle, with steps for supplying credentials.
- Recorded that the Kaggle API token is configured in the cloud environment and how agents should use it.

## 2026-10-18 - 1 Kings Extraction
- Extracted and aligned 1 Kings (816 verse pairs, zero missing and zero empty on both sides), bringing the Bible corpus to 28 books. Not yet retrained, so it is not reflected in the metrics.

## 2026-10-18 - Run 15 Evaluation (2 Chronicles)
- Retrained twice on 26,568 pairs including 2 Chronicles and recorded the average in the README (Ki to En 27.01 BLEU, En to Ki 34.30). Kikuyu to English fell for the fourth averaged run in a row, and this time both runs agree, so the drop is likely real. The probable cause is that the small validation set is all New Testament letters while every recent book added is Old Testament.

## 2026-10-18 - Seeded 80/10/10 Evaluation Split
- Training and evaluation now use a fixed, seeded random split across every book (80% train, 10% validation, 10% test) instead of the last 100 verses, so scores reflect the whole corpus rather than one New Testament letter. The split is rebuilt with `uv run python -m scripts.prepare_dataset` from all parallel CSVs, with 158 exact duplicate pairs removed so none can appear in both train and validation.
- Fixed loading of split files where a verse starts with a quotation mark, which previously merged many rows into one.

## 2026-10-18 - Agent Instructions
- Added GPU and compute hygiene rules for agents: check that no Taura Kaggle job is already running before starting one, make every GPU job finish on its own, and stop leftover local training at the end of each session, to save GPU and container hours.

## 2026-10-18 - Run 16 Evaluation (new split baseline)
- Retrained twice on the new seeded split (21,781 training pairs, 1 Kings included) and recorded the average in the README as a new baseline: Ki to En 30.82 BLEU, En to Ki 35.84, scored on 2,723 validation verses from every book. The two runs agree within 2.5 BLEU, so the new validation set is far more stable than the old 100-verse one; these numbers are not comparable with Runs 1-15.

## 2026-10-18 - Neural Translation Experiments
- Fine-tuned two compact neural models on the free Kaggle GPU and scored them on the new validation split: a small Marian model (78 MB per direction, trained in 20 minutes) reached 39.21 BLEU Kikuyu to English and 22.13 English to Kikuyu, and a larger NLLB-600M model reached 37.95 and 27.51 but runs about 3.5 times slower on CPU.
- The API's `/translate` endpoint now has a `neural` method that serves the Marian models on CPU (download them from the private Hugging Face repo Garnet-Owl/taura-marian-kikuyu-english into `models/marian-ct2-int8/`).

## 2026-10-18 - Stable Evaluation Split
- The 80/10/10 split now places each verse pair by a seeded hash of its text instead of a shuffle, so adding a new book only adds pairs and never moves existing ones between train, validation and test. Future runs can be compared on the same validation verses as the corpus grows (rebuilt split: 21,805 / 2,771 / 2,650 pairs).

## 2026-10-18 - 1 Samuel Extraction
- Extracted and aligned 1 Samuel (810 verse pairs, zero missing and zero empty on both sides), bringing the Bible corpus to 29 books. Two English PDF pages carry wrong headers (page 296 says 3:7-3:9 but runs to 4:9), so the extractor corrects them; otherwise 21 English verses would have been empty and their neighbours misaligned.

## 2026-10-18 - Run 17 Evaluation (1 Samuel, stable split baseline)
- Retrained twice with 1 Samuel on the new stable split (22,467 training pairs) and recorded the average in the README as a new baseline: Kikuyu to English 33.01 BLEU, English to Kikuyu 34.67, scored on 2,836 validation verses. The changes from Run 16 are within run-to-run noise, and later runs can now be compared directly with this one.

## 2026-10-18 - 2 Kings Extraction
- Extracted and aligned 2 Kings (719 verse pairs, zero missing and zero empty on both sides), bringing the Bible corpus to 30 books. Page headers in both PDFs were correct for this book, and the verses at every page break and the longest and shortest pairs were checked by hand to confirm the alignment.

## 2026-10-18 - Shorter README
- The README's performance section is now one small table with the starting run and the latest runs only, without the long per-run commentary; older results stay in this changelog and the git history.

## 2026-10-18 - Run 18 Evaluation (2 Kings)
- Retrained twice with 2 Kings (23,047 training pairs) and scored on the same stable validation verses as Run 17 plus 2 Kings' share (2,906 pairs): Kikuyu to English 31.42 BLEU, English to Kikuyu 34.33. Both are slightly below Run 17 but within its run-to-run spread, and the two runs agree within 0.8 BLEU, so adding 2 Kings did not measurably change quality.

## 2026-10-18 - Marian Retrain (N3)
- Retrained the small Marian neural models on the stable split, training English to Kikuyu for 7 full epochs instead of stopping at a time limit. English to Kikuyu rose from 22.13 to 25.19 BLEU and Kikuyu to English held at 39.56, measured on CPU (0.6 s and 1.3 s per sentence, 78 MB per direction). The new models replace the old ones in the Hugging Face repo Garnet-Owl/taura-marian-kikuyu-english.

## 2026-10-31 - 2 Samuel Extraction
- Added the 2 Samuel extractor and aligned corpus with 695 validated verse pairs (zero missing or empty), the only book from a local branch that had not already been extracted on main. The split grew append-only to 23,593 training, 2,984 validation and 2,867 test pairs. Retraining (Run 19) is still pending.

## 2026-10-31 - Run 19 Evaluation (2 Samuel)
- Retrained twice with 2 Samuel (23,593 training pairs) and scored on 2,984 validation verses (Run 18's plus 2 Samuel's 78): Kikuyu to English 35.11 BLEU, English to Kikuyu 34.87. The Kikuyu to English rise over Run 18 (31.42) is within the 2.2 BLEU gap between the two retrains, so adding 2 Samuel made no clearly measurable change.

## 2026-10-31 - Joshua Extraction
- Extracted and aligned Joshua (658 verse pairs, zero missing and zero empty on both sides), bringing the Bible corpus to 32 books. Some Kikuyu verses come out with words run together because of the PDF text layer (for example 10:38), and a few verse boundaries differ between the two translations (22:11-12); the pairs are still aligned verse for verse.

## 2026-10-31 - Marian English to Kikuyu Retrain (N4)
- Retrained the English to Kikuyu neural model for 12 epochs instead of 7, on the current training split (now including 2 Samuel and Joshua). On the same 3,042 validation verses it scores 26.39 BLEU against 25.15 for the previous model, with the same size (78 MB) and CPU speed (about 2 s per sentence with beam 4). It replaces the English to Kikuyu model in the Hugging Face repo Garnet-Owl/taura-marian-kikuyu-english; Kikuyu to English is unchanged.

## 2026-10-31 - Judges Extraction
- Extracted and aligned Judges (618 verse pairs, zero missing and zero empty on both sides), bringing the Bible corpus to 33 books. Several English page headers skip chapters (10 and 15), so verse positions were checked by hand around those pages; a few Kikuyu verses split sentences differently from English, but pairs stay aligned verse for verse. The split grew append-only to 24,628 train, 3,096 validation and 2,995 test pairs.

## 2026-10-31 - Run 20 Evaluation (Joshua and Judges)
- Retrained twice with Joshua and Judges (24,628 training pairs) and scored on 3,096 validation verses: Kikuyu to English 31.79 BLEU, English to Kikuyu 35.87. The two retrains differ by about 2.5 BLEU in each direction, so adding the two books did not measurably change quality.

## 2026-10-31 - Nehemiah Extraction
- Extracted and aligned Nehemiah (406 verse pairs, zero missing and zero empty on both sides), bringing the Bible corpus to 34 books. The Kikuyu cleaner now removes a trailing number only from a chapter's last verse, so the population counts in the Nehemiah 7 lists (for example "ciarĩ 372") are kept. The split grew append-only to 24,958 train, 3,135 validation and 3,032 test pairs.

## 2026-10-31 - Run 21 Evaluation (Nehemiah) and Memory-Safe Evaluation
- Retrained twice with Nehemiah (24,958 training pairs) and scored on 3,135 validation verses: Kikuyu to English 35.69 BLEU, English to Kikuyu 36.63. The rise over Run 20 (31.79 / 35.87) is inside the run-to-run spread seen in earlier runs, so Nehemiah made no clearly measurable change.
- Embedding extraction now limits parallel workers by available memory (2 on a 15 GB machine) so training and evaluation no longer crash with out-of-memory errors on smaller machines.

## 2026-10-31 - README: Run the Neural Translator
- The README now links the public Hugging Face model repo (Garnet-Owl/taura-marian-kikuyu-english) and gives copy-paste steps to download the CPU models and start the translator on a local PC. The project rules now say the code and Hugging Face repos must stay public.

## 2026-10-31 - Web UI Neural Method
- The web UI now has a Neural option (the fine-tuned Marian models) and uses it by default, so it works on a PC without the large FastText models. If the neural models are not installed the Neural button is disabled and Retrieval is selected. The README copy steps were made safer so a repeated run cannot leave the model files in a nested folder.

## 2026-10-31 - Revelation Extraction
- Extracted and aligned Revelation (404 verse pairs, zero missing and zero empty on both sides), bringing the Bible corpus to 35 books. A verse that opens a page (17:18) was being swallowed by the previous verse; the marker search now accepts a number at the start of the page text. A few Kikuyu words in 1:1 run together because of the PDF text layer. The split grew append-only to 25,270 train, 3,178 validation and 3,079 test pairs.

## 2026-10-31 - Run 22 and Published FastText Models
- Trained the FastText + Procrustes models on Kaggle with Revelation included (25,270 training pairs) and scored 3,178 validation verses: Kikuyu to English 35.74 BLEU, English to Kikuyu 36.83, the same as Run 21 within run-to-run noise.
- The models are now public in the `fasttext/` folder of the Hugging Face repo Garnet-Owl/taura-marian-kikuyu-english, and the README explains how to download them so nobody has to retrain.

## 2026-10-31 - Daniel Extraction
- Extracted and aligned Daniel (357 verse pairs, zero missing and zero empty on both sides), bringing the Bible corpus to 36 books. The Kikuyu PDF prints the wrong chapter number (10 instead of 11) in the page headers of Daniel 10:4 to 12:4, so those three page ranges are set by hand from the page text. Some Kikuyu words run together because of the PDF text layer (for example 2:49). The split grew append-only to 25,534 train, 3,222 validation and 3,128 test pairs; retraining on it is still pending.

## 2026-10-31 - Hebrews Extraction
- Extracted and aligned Hebrews (303 verse pairs, zero missing and zero empty on both sides), bringing the Bible corpus to 37 books. Verse boundaries differ slightly between the Kikuyu and English translations in places (for example 10:21), but pairs stay aligned verse for verse. The split grew append-only to 25,770 train, 3,249 validation and 3,168 test pairs; retraining on it is still pending.

## 2026-10-31 - Stray Chapter Numbers Removed From Verses
- 148 verses at the end of a chapter (mostly Genesis, Jeremiah, Proverbs and Ecclesiastes, a few in Acts, Matthew and others) ended with the next chapter's number in both languages, for example "a sixth day. 2". The aligned CSVs are cleaned and the extractor orchestrator now removes such numbers automatically; counts inside verses are never touched. Because the split is chosen by the verse text, 117 of these changed verses moved between splits (now 25,770 train, 3,254 validation and 3,163 test pairs), so the next run's validation set differs slightly from Run 22's.

## 2026-10-31 - Ezra Extraction
- Extracted and aligned Ezra (280 verse pairs, zero missing and zero empty on both sides), bringing the Bible corpus to 38 books. Footnote marks such as † stay in some verses, as in the other books. The split grew to 25,992 train, 3,279 validation and 3,192 test pairs (4 existing pairs moved between splits because of duplicate handling); retraining on it is still pending.

## 2026-10-31 - Run 23 Evaluation (Daniel, Hebrews, Cleaned Chapter Numbers)
- Retrained FastText + Procrustes on the Kaggle GPU with Daniel, Hebrews and the cleaned verses (25,770 training pairs) and scored 3,254 validation verses: Kikuyu to English 37.64 BLEU, English to Kikuyu 35.81. Compared with Run 22 (35.74 / 36.83) the changes are within run-to-run noise, so the extra books and the cleaning made no clearly measurable difference. The published models are unchanged.

## 2026-10-31 - Zechariah Extraction
- Extracted and aligned Zechariah (211 verse pairs, zero missing and zero empty on both sides), bringing the Bible corpus to 39 books. Verse lengths in the two languages agree closely, and chapter-final verses end cleanly. The split grew append-only to 26,147 train, 3,309 validation and 3,218 test pairs; retraining on it is still pending.

## 2026-11-01 - Run 24 Evaluation (Ezra, Zechariah)
- Retrained FastText + Procrustes on the Kaggle GPU with Ezra and Zechariah (26,147 training pairs) and scored 3,309 validation verses: Kikuyu to English 36.13 BLEU, English to Kikuyu 37.32. Versus Run 23 (37.64 / 35.81) one direction fell and the other rose by about the same amount, within run-to-run noise, so the two books made no clearly measurable difference. Published models are unchanged.

## 2026-11-01 - Hosea Extraction
- Extracted and aligned Hosea (197 verse pairs, zero missing and zero empty on both sides), bringing the Bible corpus to 40 books. Chapter-final verses end cleanly and verse lengths in the two languages agree. The split grew append-only to 26,308 train, 3,328 validation and 3,235 test pairs; retraining on it is still pending.

## 2026-11-01 - Esther Extraction
- Extracted and aligned Esther (167 verse pairs, zero missing and zero empty on both sides), bringing the Bible corpus to 41 books. Chapter-final verses end cleanly and verse lengths agree; one verse (3:9) has glued Kikuyu words from the PDF, a known cleanup item. The split grew append-only; retraining on it is still pending.

## 2026-11-01 - Run 25 Evaluation (Hosea, Esther)
- Retrained FastText + Procrustes on the Kaggle GPU with Hosea and Esther (26,439 training pairs) and scored 3,346 validation verses: Kikuyu to English 34.86 BLEU, English to Kikuyu 37.94. Versus Run 24 (36.13 / 37.32) one direction fell slightly and the other rose slightly, within run-to-run noise, so the two books made no clearly measurable difference. Published models are unchanged.

## 2026-10-31 - Lamentations Extraction
- Extracted and aligned Lamentations (154 verse pairs, zero missing and zero empty on both sides), bringing the Bible corpus to 42 books. Verse 1 and chapter-final verses are clean; the split grew append-only to 26,565 train, 3,357 validation and 3,270 test pairs, and retraining on it is still pending.

## 2026-10-31 - Amos Extraction
- Extracted and aligned Amos (146 verse pairs, zero missing and zero empty on both sides), bringing the Bible corpus to 43 books. Footnote symbols (asterisk, dagger) are now stripped from the verse text. The split grew append-only to 26,683 train, 3,371 validation and 3,284 test pairs; retraining on it is still pending.

## 2026-10-31 - Run 26 Evaluation (Lamentations)
- Retrained FastText + Procrustes on the Kaggle GPU with Lamentations (26,565 training pairs) and scored 3,357 validation verses: Kikuyu to English 35.70 BLEU, English to Kikuyu 37.55. Versus Run 25 (34.86 / 37.94) one direction rose slightly and the other fell slightly, within run-to-run noise. Published models are unchanged.

## 2026-11-01 - Song of Solomon Extraction
- Extracted and aligned Song of Solomon (117 verse pairs, zero missing and zero empty on both sides), bringing the Bible corpus to 44 books. The English speaker labels (Beloved, Lover, Friends) and footnote marks are removed so they do not leak into translations. The split grew append-only to 26,780 train, 3,378 validation and 3,297 test pairs; retraining on it is still pending.

## 2026-11-01 - Run 27 Evaluation (Amos, Song of Solomon)
- Retrained FastText + Procrustes on the Kaggle GPU with Amos and Song of Solomon (26,780 training pairs) and scored 3,378 validation verses: Kikuyu to English 34.89 BLEU, English to Kikuyu 35.03. Versus Run 26 (35.70 / 37.55) both fell, English to Kikuyu by 2.5 BLEU; the validation set gained 21 poetic/prophetic verses with unusual wording and the retrieval method varies run to run, so this is likely noise rather than damage from the new books. Published models are unchanged.

## 2026-11-01 - Micah Extraction
- Extracted and aligned Micah (105 verse pairs, zero missing and zero empty on both sides), bringing the Bible corpus to 45 books. The split grew append-only to 26,863 train, 3,388 validation and 3,309 test pairs; retraining on it is next.

## 2026-11-01 - Run 28 Evaluation (Micah)
- Retrained FastText + Procrustes on the Kaggle GPU with Micah (26,863 training pairs) and scored 3,388 validation verses: Kikuyu to English 35.05 BLEU, English to Kikuyu 39.32. Versus Run 27 (34.89 / 35.03) both rose, English to Kikuyu by 4.3 BLEU, undoing the Run 27 dip; run-to-run noise is about 3 BLEU, so this is mostly noise. Published models are unchanged.

## 2026-11-01 - 1 Timothy Extraction
- Extracted and aligned 1 Timothy (113 verse pairs, zero missing and zero empty on both sides), bringing the Bible corpus to 46 books. The split grew to 26,950 train, 3,401 validation and 3,322 test pairs; retraining on it is next.

## 2026-11-01 - Run 29 Evaluation (1 Timothy)
- Retrained FastText + Procrustes on the Kaggle GPU with 1 Timothy (26,950 training pairs) and scored 3,401 validation verses: Kikuyu to English 36.35 BLEU, English to Kikuyu 35.91. Versus Run 28 (35.05 / 39.32) Kikuyu to English rose 1.3 and English to Kikuyu fell 3.4 BLEU; this is inside the ~3 BLEU retrain noise, so one book made no measurable difference.

## 2026-11-01 - Nahum Extraction
- Extracted and aligned Nahum (47 verse pairs, zero missing and zero empty on both sides), bringing the Bible corpus to 47 books. The split grew append-only to 26,989 train, 3,403 validation and 3,328 test pairs.

## 2026-11-01 - Marian English-to-Kikuyu Experiment (N5)
- Retrained the neural English-to-Kikuyu model on all 46 books: 26.79 BLEU, about the same as before (26.39), at 1.5 s per sentence on CPU and 78 MB. Starting from a Swahili-only base model was far worse (7.97 BLEU), so we keep the multilingual base. The published model is unchanged.

## 2026-11-01 - James Added
- Added the book of James (108 verse pairs, none missing or empty), bringing the corpus to 48 books. The train/validation/test split was rebuilt with the new verses (27,071 / 3,415 / 3,342 pairs).
- Retrained the FastText translator with James included (Run 30): Kikuyu→English 35.5 BLEU, English→Kikuyu 36.2 BLEU, unchanged within normal run-to-run variation. Published models are unchanged.

## 2026-11-01 - 1 Peter Added
- Added the book of 1 Peter (105 verse pairs, none missing or empty), bringing the corpus to 49 books. The split grew append-only to 27,153 train, 3,427 validation and 3,353 test pairs.
- Retrained FastText with 1 Peter (Run 31): Kikuyu→English 36.0 BLEU, English→Kikuyu 35.3 BLEU, unchanged within normal run-to-run variation. Published models are unchanged.

## 2026-11-01 - 1 John Added
- Added the book of 1 John (105 verse pairs, none missing or empty), bringing the corpus to 50 books. The Kikuyu text of 1 John 5:7 carries an extra clause that the English text does not have, so it is trimmed to keep that pair matched. The split grew append-only to 27,236 train, 3,445 validation and 3,357 test pairs.

## 2026-11-01 - 2 Timothy Added
- Added the book of 2 Timothy (83 verse pairs, none missing or empty), bringing the corpus to 51 books. The split grew append-only to 27,306 train, 3,452 validation and 3,363 test pairs.

## 2026-11-01 - FastText Run 32
- Retrained FastText with 1 John (Run 32): Kikuyu→English 34.9 BLEU, English→Kikuyu 36.2 BLEU, unchanged within normal run-to-run variation. Published models are unchanged.

## 2026-11-01 - Training Policy
- Wrote down the rule that every model is always trained on all the data (old books plus new ones), never on the new data alone, and that published models get a final pass on train, validation and test together.

## 2026-11-01 - Ruth Added
- Added the book of Ruth (85 verse pairs, none missing or empty), bringing the corpus to 52 books. The split grew append-only to 27,372 train, 3,461 validation and 3,373 test pairs.

## 2026-11-01 - Joel Added
- Added the book of Joel (73 verse pairs, none missing or empty), bringing the corpus to 53 books. The split grew append-only to 27,432 train, 3,469 validation and 3,378 test pairs.

## 2026-11-01 - FastText Run 33
- Retrained FastText with 2 Timothy and Ruth (Run 33): Kikuyu→English 36.5 BLEU, English→Kikuyu 35.0 BLEU, unchanged within normal run-to-run variation. Published models are unchanged.

## 2026-11-01 - Model Refresh Policy
- Wrote down the rule that after every 4 new books (or a similar amount of new data) the public FastText and neural models are retrained on all data and replaced on Hugging Face, so the published models do not fall behind the corpus.

## 2026-11-01 - Roadmap Update
- Planned the next sessions: extract all 13 remaining Bible books in one go, refresh the public models, then add up to 1,000 reviewed synthetic Kikuyu-English pairs per session and retrain after every 2,000.

## 2026-11-01 - Whole Bible Complete
- Added the last 13 books (Obadiah, Jonah, Habakkuk, Zephaniah, Haggai, Malachi, 2 Thessalonians, Titus, Philemon, 2 Peter, 2 John, 3 John, Jude; 502 verse pairs, none missing or empty), so all 66 books are now in the corpus. The split grew append-only to 27,846 train, 3,510 validation and 3,425 test pairs.

## 2026-11-01 - FastText Run 34 and README Rewrite
- FastText Run 34 on all 66 books: Kikuyu→English 35.1 BLEU, English→Kikuyu 38.3 BLEU, within normal run-to-run variation. Published models are not yet refreshed.
- Rewrote the README to be shorter and better ordered, with only the latest three metric rows, and replaced the web UI screenshot with one showing the new Neural method. The "latest 3 rows" rule is now in CLAUDE.md.

## 2026-11-01 - Neural Models Refreshed (N6)
- Retrained both Marian neural models on all 66 books and replaced the public ones in Garnet-Owl/taura-marian-kikuyu-english. Held-out quality: Kikuyu→English 41.33 BLEU (was 39.56), English→Kikuyu 26.74 (was 26.79, unchanged). The published models were trained once more on train, validation and test together, so use the held-out scores as their quality reference. CPU speed on 4 cores: 1.0 s and 2.4 s per sentence, 78 MB each.
- Also refreshed the public FastText models (`fasttext/` in the same repo) with a final pass on all 66 books (train, validation and test together); use Run 34 (35.1 / 38.3 BLEU) as their held-out quality reference.

## 2026-11-01 - Neural Models Re-scored on CPU
- Re-scored the held-out Marian models on CPU (int8, beam 4, 3,510 validation pairs): Kikuyu→English 40.25 BLEU / 57.19 chrF, English→Kikuyu 26.33 / 54.57. These are slightly below the GPU-computed 41.33 and 26.74 in the N6 row, because the CPU int8 model is what users actually run. Both sets are in the same range; the scores are saved as `cpu_scores_heldout_cpu.json` in the Hugging Face repo.

## 2026-11-01 - Models Auto-Download on Startup
- The server now fetches the Marian and FastText models from Hugging Face automatically every time it starts, instead of requiring a manual `hf download` and copy. It checks the Hub repo's latest revision first and only re-downloads when it actually changed, so restarts don't re-pull several gigabytes for nothing. There is now exactly one local copy of each model family (`models/marian-ct2-int8/`, `models/fasttext-deployed/`); the old manual `models/run_hf_fasttext` folder convention is gone, and a leftover one is deleted automatically on startup. Offline use: `uv run python -m scripts.sync_models [--force]` fetches without starting the server.
- The web UI now also disables Retrieval and Word-by-Word (not just Neural) when their models aren't actually loaded, so switching methods can't select one that would just return a 503.

## 2026-11-01 - Auto-Cleanup of Interrupted Downloads
- Found during a real first-run download: if a sync is killed mid-download (closed terminal, Ctrl-C ignored), its temporary snapshot folder was left behind in `%TEMP%` forever, since nothing deletes it on its own. Every startup now clears out any leftover `taura-*-snapshot-*` folders before starting a new sync.

## 2026-11-07 - Cleaner Training Text
- The dataset builder now writes Kikuyu with the same letters everywhere (the agriculture files used ī/ū where the Bible uses ĩ/ũ) and removes footnote marks (`*`, `†`, `‡`, `§`) from both languages, so models no longer see one word spelled two ways or learn stray symbols. Splits were rebuilt: 27,846 train, 3,534 validation and 3,394 test pairs; some pairs moved between splits because their text changed, so scores on this validation set are not directly comparable with older rows.

## 2026-11-07 - Dropping Garbled Sentences
- Training and evaluation now skip the roughly 290 Kikuyu verses (under 1%) where the PDF lost the spaces between words ("Mũraikaũcioagĩcookaa…"), which taught models fake giant words. The Bible CSVs themselves are unchanged. Validation scores on the rebuilt split are not directly comparable with older rows.

## 2026-11-07 - Two Stray Verse Numbers Removed
- Psalms 1:1 (English) and 1 Samuel 4:1 (Kikuyu) began with a leftover verse number ("1 Blessed…", "20 Na rĩrĩ…") that models could learn as real text. Both are fixed, and a new test fails if any aligned verse in any book starts with a number again.

## 2026-11-07 - Marian Retrained on Cleaned Text (N7)
- Retrained both Marian neural models from scratch on the cleaned training text and scored them on the rebuilt validation split: Kikuyu→English 41.20 BLEU (N6: 41.33), English→Kikuyu 26.72 (N6: 26.74). Cleaning did not change quality measurably, so the public models were left as they are.

## 2026-11-07 - First Synthetic Sentence Batch (Unreviewed)
- Added 128 short everyday English-Kikuyu pairs in `data/synthetic/batch_001.csv`, each marked `unreviewed`. They are kept out of `data/parallel`, so they do not enter training or the validation/test splits until a Kikuyu speaker checks them. Tests now guard that every pair has both sides and a status.

## 2026-11-07 - 1,000 Synthetic Pairs (Batch 001)
- `data/synthetic/batch_001.csv` now holds exactly 1,000 English-Kikuyu pairs (128 short everyday sentences plus 872 from the public Tatoeba corpus, CC BY 2.0 FR). Each pair has a confidence score (1, 0.5 or 0.25) and a source id. They sit outside `data/parallel`, so they are not yet in training or the validation/test splits. The Kikuyu is machine-assisted and unverified by a native speaker, so train only on confidence 0.5 and above, and expect noise.
- New `scripts/select_synthetic_sources.py` picks the next unused English sentences in a fixed seeded order, skipping sentences already in the corpus and near-duplicates, so each session continues where the last one stopped. The standing rule is now written in `CLAUDE.md`: exactly 1,000 pairs per session.

## 2026-11-07 - Second Synthetic Batch (2,000 Pairs Total)
- Added `data/synthetic/batch_002.csv` with exactly 1,000 more English-Kikuyu pairs from the public Tatoeba corpus (CC BY 2.0 FR), continuing where batch 001 stopped. With batch 001 there are now 2,000 synthetic pairs, outside `data/parallel` and the validation/test splits.
- The Kikuyu is machine-assisted and unverified: 511 pairs are rated 0.5 and 489 are rated 0.25 (none rated 1), so only the 0.5 pairs are suitable for training, and expect noise.

## 2026-11-07 - Marian Retrained With Synthetic Pairs (N8)
- Retrained both Marian models from scratch on the cleaned corpus plus 1,231 synthetic pairs (confidence 0.5 and above, training only). Scores on the unchanged validation set: Ki→En 41.55 BLEU / 57.97 chrF, En→Ki 26.99 / 54.88, a gain of under 0.4 BLEU, which is within noise.
- The published Hugging Face models were not replaced because the gain is too small to justify it.

## 2026-11-07 - Third Synthetic Batch (3,000 Pairs Total)
- Added `data/synthetic/batch_003.csv` with exactly 1,000 more English-Kikuyu pairs from the public Tatoeba corpus (CC BY 2.0 FR), continuing where batch 002 stopped. With the earlier batches there are 3,000 synthetic pairs, outside `data/parallel` and the validation/test splits.
- All 1,000 are rated 0.25 (low confidence) because the Kikuyu is unverified, so none should be used for training until a native speaker checks them.

## 2026-11-07 - Test Coverage For Helper Scripts
- Added tests for the synthetic-source picker (used-id tracking, Tatoeba loading) and the manual model-sync script, which previously had none. No behaviour changed.
- Added tests for two evaluation edge cases (an empty data folder, and sentences that embed to a zero vector). No behaviour changed.

## 2026-11-07 - FastText Retrained on Cleaned Split (Run 36)
- Retrained the FastText + Procrustes retrieval models from scratch on the cleaned training split (Kaggle GPU run) and scored them on the validation set: Ki→En 36.26 BLEU / 52.21 chrF, En→Ki 36.64 / 57.73. The validation set changed since Run 34 (35.13 / 38.35 BLEU), so the numbers are not directly comparable. Neural Marian models remain far stronger for Ki→En (41.6 BLEU); published models were not changed.

## 2026-11-07 - Marian En→Ki with more epochs (N9)
- Trained English→Kikuyu for 20 epochs instead of 12: 27.2 BLEU vs 27.0, a difference within normal noise. More epochs do not help, so the published models are unchanged.

## 2026-11-08 - Back-translation test (N10)
- Tried adding 20,000 machine-translated Kikuyu sentences (made from English Tatoeba text) to the Kikuyu→English training data. It made the model worse (35.3 BLEU vs 41.6), so we will not use it. Published models are unchanged.

## 2026-11-08 - Bigger Model Test for English→Kikuyu (N11)
- Fine-tuned NLLB-600M for English→Kikuyu: 29.08 BLEU vs 26.99 for the current small model, a real gain of about 2 BLEU. But it is 631 MB and takes about 2 seconds per sentence on a CPU, so it is too heavy to serve; published models are unchanged.

## 2026-11-08 - NLLB Speed Check (N12)
- Tried to make the bigger English→Kikuyu model fast enough to serve by decoding greedily and with fewer beams on CPU: still 1.4 s per sentence (2.1 s with beam 4) on 4 threads, against a fraction of a second for Marian. Not shippable as is; the next step is to distil it into a small Marian model.

## 2026-11-08 - Distilling the Big Model (N13)
- Had the big English→Kikuyu model write 26,751 extra training sentences for the small, fast model. It did not help (26.7 BLEU vs 27.2), so the small model is unchanged and still the one we serve.

## 2026-11-08 - Regularisation Test (N14)
- Tried label smoothing and higher dropout when training the small Kikuyu→English model: 35.5 BLEU vs 41.6, clearly worse, so we keep the current training recipe. The English→Kikuyu half of the test ran out of GPU memory and was not repeated.

## 2026-12-05 - Test Coverage For Run-Folder Selection
- Added tests for how the project picks the latest FastText training run (prefers the newest complete run, falls back sensibly when none exist). No behaviour changed.

## 2026-12-05 - Test Coverage For Text Extraction Helpers
- Added tests for the Bible monolingual text extractor and the seed-dictionary builder, which previously had none. No behaviour changed.

## 2026-12-05 - Test Coverage For Server Startup Helpers
- Added tests for how the server loads parallel data, the optional neural model, startup model sync and the model-info endpoint (including a corrupt metrics file). No behaviour changed.

## 2026-12-05 - Test Coverage For Embedding Helpers
- Added tests for how the retrieval model reads machine memory and for its safe fall-back to the CPU when the GPU similarity step fails. No behaviour changed.

## 2026-12-05 - Decoding Settings Check For English→Kikuyu (N15)
- Tried different search widths and length settings when the small English→Kikuyu model writes its translation. A wider search gained only 0.3 BLEU while taking twice as long; a narrow one lost 2 BLEU; a repetition penalty hurt. The current setting (4 beams) stays. The published model has seen the validation sentences, so these numbers only compare settings with each other and are not a quality score.

## 2026-12-05 - Tests For Neural Model Loading
- Added tests for loading the neural translation models (CPU, int8, both tokenizers, only the directions present on disk). No behaviour changed.
## 2026-12-05 - More Tests For The Synthetic-Sentence Picker
- Added tests for the script that picks the next English sentences for translation (the known-sentence check and the command-line entry point). No behaviour changed.

## 2026-12-06 - Evaluation Script Safety Test
- Added a test that the offline evaluation script stops with a clear error when the trained models are missing, instead of crashing. No behaviour changed.

## 2026-12-06 - Filtered Distillation Test (N16)
- Retested copying the big English→Kikuyu model into the small fast one, this time keeping only the best half of its sentences. Result: 26.8 BLEU vs 27.2 today, so no gain and the served model is unchanged.

## 2026-12-06 - Split File Writer Test
- Added a test that the train/validation/test files stay one sentence pair per line even when a sentence contains tabs or line breaks. No behaviour changed.

## 2026-12-06
- Tested a second filtered-distillation variant for English to Kikuyu (26.93 BLEU / 54.95 chrF); no real gain over the current model, so the published models are unchanged.

## 2026-12-06 - Candidate Retrieval And API Error Tests
- Added tests for the "top matching sentences" feature (ordering, limits, empty and zero-signal cases) and for the API's "model not loaded" errors. No behaviour changed.

## 2026-12-06 - Full Evaluation Run Test
- Added tests for a complete offline evaluation run: scores for both directions are saved, existing entries in the metrics file are kept, and a corrupt metrics file no longer stops the run. No behaviour changed.

## 2026-12-06 - Server Start-Up Tests
- Added tests for how the server loads the word-vector models when it starts: it stays safely idle when files are missing, builds both translation directions when they exist, and trims the sentence memory to match saved embeddings. No behaviour changed.

## 2026-12-06 - Training Script Data Helper Tests
- Added tests for how the training script reads sentence files, skips incomplete rows, writes its text files and saves scores (keeping earlier evaluation results, and surviving a damaged scores file). No behaviour changed.

## 2026-12-06 - Word Lookup Index Tests
- Added tests for the fast word-lookup index used by the word-vector translator: it covers every target word with unit-length vectors, and the translator keeps working with plain search when the optional index library is missing. No behaviour changed.

## 2026-12-06 - Graphics-Card Fallback Tests For Alignment
- Added tests that word-vector alignment and its refinement step still give the right answer on a normal processor when the graphics-card path fails. No behaviour changed.

## 2026-12-06 - Bible Extraction Runner Tests
- Added tests for the script that runs the Bible book extractors: every registered book has an aligned file, names are unique, a single book can be chosen by name, and an unknown name writes nothing. No behaviour changed.

## 2026-12-06 - Parallel Embedding And Retrieval Edge Tests
- Added tests for the multi-process sentence-embedding helper and for the closest-sentence lookup when there are no target sentences, the query maps to nothing, or some target embeddings are blank. No behaviour changed.

## 2026-12-06 - Training Run Bookkeeping Tests
- Added tests for how training runs are tracked: reusing a saved word-vector model, training a new one, resuming an unfinished run, and starting a fresh run folder after a finished one. No behaviour changed.

## 2026-12-06 - Dataset Splitting Tests
- Added tests for the train/validation/test splitters: sizes match the ratios, seeds give repeatable splits, and adding new data never moves an existing pair between splits. No behaviour changed.

## 2026-12-06 - Seed Dictionary Spreadsheet Tests
- Added tests for building the starter word list from an Excel workbook: sheets without both language columns are skipped, and a workbook with none raises a clear error. No behaviour changed.

## 2026-12-06 - New Data Survey And Next Experiment Plan
- Looked for more Kikuyu-English data online. One new, openly licensed set is a good candidate (about 3,850 agriculture sentence pairs, Apache-2.0); a large 94k-pair set of publication text is approved by the owner for use, with the licence question left to them. Recorded the plan to try a trimmed-down NLLB model for English to Kikuyu next.

## 2026-12-06 - Fetch Third-Party Data Without Copying It
- Added a script that downloads two public Kikuyu-English datasets (about 99,800 new sentence pairs) from their original Hugging Face links into a git-ignored folder. The text is used for training only and is never stored in or redistributed by this repo; the README lists the links.

## 2026-12-06 - Third External Dataset Added To The Fetch Script
- The fetch script now also pulls a gated English-Kikuyu set after access was granted, keeping about 23,600 of its 380,000 rows (best quality score, no repeats, sensible length match) because most of the rest was repeated or misaligned. Still downloaded on demand, never stored in git.

## 2026-12-06 - External Data Prepared As Train-Only
- `scripts.prepare_dataset` now also writes a git-ignored `train_external.tsv` (about 123,000 pairs from the downloaded third-party sets), dropping anything that shares a sentence with validation or test, so held-out scores stay honest. The regular train, validation and test files are unchanged.

## 2026-12-06 - Licence Check Of Other Kikuyu Datasets
- Looked at four other public Kikuyu datasets on Hugging Face: none states a licence, so none is added. Two English-Kikuyu sets are tiny (about 420 and a few thousand rows), one is audio only (214 GB, gated), and one is Kikuyu-Swahili, not English.

## 2026-12-06 - Leave Out One External Source For Ablations
- `scripts.prepare_dataset --exclude-source <name>` now skips a chosen downloaded dataset when building the extra training file, so we can test whether a noisy source (for example the web comments) helps or hurts without editing files by hand.
- Surveyed more sources: the Kikuyu Wikipedia dump is tiny (about 1.8 MB compressed), the Kikuyu-Swahili set has no English side, and the other small Hugging Face sets have no stated licence or are only a few hundred pairs, so none were added.


## 2026-12-06 - Licence Check Of Other Kikuyu Datasets
- Looked at four other public Kikuyu datasets on Hugging Face: none states a licence, so none is added. Two English-Kikuyu sets are tiny (about 420 and a few thousand rows), one is audio only (214 GB, gated), and one is Kikuyu-Swahili, not English.

## 2026-12-06 - Normal Punctuation In Downloaded Training Text
- About 97% of the big downloaded publication set had spaced-out punctuation ("word , word 's"), unlike the Bible text and the validation set, which would teach the model to write that way and cost score. `scripts.prepare_dataset` now rejoins it into normal spacing for all downloaded data, and the Kaggle training data was refreshed to match.

## 2026-12-06 - Cleaner External Training Pairs
- Downloaded training text now also has "house - to - house" style spaced hyphens closed up (17% of it had them, against 0.1% of the Bible text), and pairs whose Kikuyu and English lengths differ by more than about 3 to 1 are dropped as likely misaligned (about 1,000 pairs). Held-out data is unchanged.

## 2026-12-06 - Extra Web Data Did Not Help Translation Scores
- Trained the small translation models with about 123,000 extra downloaded sentence pairs added. Scores on the held-out Bible-heavy set got worse (Kikuyu to English 38.9 vs 41.6, English to Kikuyu 25.3 vs 27.0 BLEU), probably because the extra text is a different style. Not published; the live models are unchanged.
