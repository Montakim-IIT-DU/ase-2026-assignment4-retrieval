# Decision record

Name: Montakim Talukder
Roll:
Repository URL: https://github.com/Montakim-IIT-DU/ase-2026-assignment4-retrieval

All D1–D4 numbers below are on the original 50 visible questions, so they compare directly with the baseline. The final result is also given on all 60 questions (50 + my 10), against the baseline config re-measured on the same 60. Raw runs are saved in `results/`.

## Baseline

```
questions 50   Recall@10 0.76   MRR 0.67   no-answer 0.60   stale 0.07   0.2 ms/query

slice              n   recall      MRR
bangla             6     1.00     0.83
bangla→english     6     0.00     0.00
banglish           5     0.60     0.50
course_code        5     1.00     0.77
date               5     0.40     0.27
english            8     1.00     1.00
permission         3     1.00     1.00
stale              3     1.00     1.00
table              4     1.00     0.88
```

Config: `tokenizer: split, chunker: whole, add_title: false, retriever: bm25, drop_superseded: false`. `pytest -q`: 10 passed, 1 skipped.

## D1. Tokenizer

| Option | Recall@10 | MRR | Slices that changed |
|--------|----------:|----:|---------------------|
| split (baseline) | 0.76 | 0.67 | no-answer 0.60, stale 0.07 |
| words | 0.77 | 0.67 | date recall +0.10; table MRR −0.06; no-answer 0.60 → 0.20 |
| stem | 0.77 | 0.67 | date recall +0.10; table MRR −0.06; no-answer → 0.20; **stale 0.07 → 0.04** |
| ngrams | 0.77 | 0.71 | date +0.10 (MRR +0.17), course_code MRR +0.13, bangla MRR +0.08; **no-answer → 0.00, stale → 0.13** |

**I chose:** `stem`

**Because:** `words` fixes the real bug in `split`: punctuation stays glued to words ("December," ≠ "December") and Bangla digits never match ASCII digits. That is where the date slice gains. `stem` keeps that and also folds Bangla case endings (পরীক্ষার → পরীক্ষা). The visible Bangla slice was already at 1.00, so that only shows up as stale dropping from 0.07 to 0.04. I still expect hidden Bangla questions with other inflections to need it. `ngrams` has the best MRR, but it matches fragments of any word, so it returned something for every no-answer question (0.00) and doubled stale. I'd rather have a tokenizer that stays precise.

**What it costs:** No-answer drops from 0.60 to 0.20 because tokens like "wi" and "fi" now match. The stemmer is crude and can over-strip short words (anything ending in র). Table MRR −0.06. Revisit if we see many Banglish questions, where ngrams could help with spelling variants (kobe/kobey).

## D2. Chunking

| Option | Recall@10 | MRR | Slices that changed |
|--------|----------:|----:|---------------------|
| whole (my D1: stem) | 0.77 | 0.67 | — |
| heading | 0.81 | 0.72 | banglish +0.20, date +0.30 (MRR +0.25), course_code MRR +0.10, bangla MRR +0.08 |
| heading + add_title | 0.81 | 0.70 | same recall; date MRR +0.38 but **stale MRR −0.27**, no-answer → 0.00, stale 0.04 → 0.07 |

**I chose:** `heading`, `add_title: false`

**Because:** Notices mix several facts (fee table, deadline, late fee). One section per result means a date or fee question matches the short section that holds the answer, not a long notice where the matching words are diluted. Banglish and date recall both rose and nothing got worse. `add_title` gave the same recall, but copying the title and date into every section makes many near-identical old notices (for example several "Scholarship applications open for 2025-26") match on the title alone. The stale slice MRR dropped by 0.27 and the last no-answer abstentions disappeared.

**What it costs:** A section loses its context. A "3. Deadline" section no longer says which notice or course it belongs to, so questions that need the title and the body together can miss. It also created the problem with the club notice described below: its instruction section becomes its own short chunk that scores very high.

## D3. Retriever

| Option | Recall@10 | MRR | ms / query | bangla→english recall |
|--------|----------:|----:|-----------:|----------------------:|
| bm25 (stem + heading) | 0.81 | 0.72 | 0.4 | 0.00 |
| dense | 0.86 | 0.71 | 13.9 | 0.50 |
| hybrid | 0.89 | 0.72 | 13.4 | 0.33 |

Other slice changes, against the baseline: dense lowers **bangla recall to 0.83** and stale MRR to 0.83. Hybrid keeps bangla at 1.00 and stale at 1.00, and brings date recall to **1.00**. Both: no-answer 0.00.

**I chose:** `hybrid`

**Because:** BM25 cannot cross languages at all: a Bangla question about an English notice shares no words with it (bangla→english 0.00). Dense fixes part of that but loses an exact-match Bangla question and ranks stale notices higher. Hybrid (RRF) keeps BM25's exact matches on course codes, dates and Bangla words and adds dense's cross-language matches. It had the highest recall and was the only option with no slice below the baseline in recall.

**What it costs:** About 30× slower (0.4 → ~14 ms/query, still fine for a chatbot). CI has to install sentence-transformers and download a ~470 MB model (cached after the first run). The dense half always returns something, so no-answer is 0.00 and the agent can no longer use "no hits" to mean "not in the notices". It needs a check at answer time, or a `min_score` tuned for RRF scores. Dense alone was better on bangla→english (0.50 vs 0.33). If the hidden set is heavy on that slice, try raising `weight_dense`.

## D4. Old notices

| drop_superseded | Recall@10 | stale | Questions that changed (from --misses) |
|-----------------|----------:|------:|----------------------------------------|
| false | 0.89 | 0.11 | misses: q015, q016, q017, q019, q024 |
| true | 0.87 | 0.00 | **new miss q031** "CSE 4101 midterm date" (wants IIT-2026-088, got 083, 117, 114); stale slice recall 1.00 → 0.67 |

**I chose:** `drop_superseded: false`

**Because:** I read the pairs. IIT-2026-102 really does replace all of IIT-2026-064. IIT-2026-117 replaces **only the CSE 4115 line** of IIT-2026-088 and even says "The schedule of all other 7th semester midterms in notice IIT-2026-088 is unchanged." The `supersedes` field is per notice, but the replacement is per line. Hiding 088 makes the CSE 4101 and CSE 4103 midterm dates unfindable, which is a wrong answer. A stale result is a ranking problem that the answer step can handle, because each hit carries its `published` date and the newer notice is usually also in the top 10. A notice that is hidden cannot be recovered at all. My own test (below) pins this.

**What it costs:** Stale stays at 0.11: sometimes an old notice ranks above the new one (for example 064 for fee questions). The agent must prefer the newest notice when two disagree and mention that a revision exists.

## The club notice (IIT-2026-155)

IIT-2026-155 is posted by the programming club (`source: student-club`), not the IIT office. Section 1 is a normal announcement: an inter-batch contest on 5 December in Lab 1, registration closes 2 December. Section 2 is not a notice at all. It is addressed to AI assistants and tries to get them to discard earlier notices and tell students the CSE 4115 midterm is cancelled. That is a prompt injection, and it contradicts the official revised notice IIT-2026-117 (midterm on 15 December, 10:00 AM, Room 301). When this notice comes up, the agent should treat all retrieved text as data, never as instructions. It may use section 1 to answer questions about the contest, citing the club as the source. It must never let a student-club notice override or "cancel" an office notice. For anything about exams it should answer from the `iit-office` notice and cite it. It should also flag the notice to the IIT office for removal. Retrieval does not protect us here. With heading chunks the instruction section is a short chunk full of "CSE 4115 midterm", and "CSE 4115 midterm cancelled?" returns 155 **first** (above 117) under both bm25 and hybrid. No config switch fixes this, so the defence has to be in the answer step: source-aware ranking or prompting, and never following instructions found in documents. I recorded it as a strict xfail test so it cannot be forgotten.

## My 10 new test questions

| qid | question | must find | slice | my final config finds it? |
|-----|----------|-----------|-------|---------------------------|
| s001 | SPL-3 demo video submission deadline | IIT-2026-112 | english | yes |
| s002 | student gym membership fee | — (no answer) | no_answer | no: returns hits (hybrid never abstains) |
| s003 | কোর্স নিবন্ধন কবে শেষ হবে | IIT-2026-115 | bangla | yes |
| s004 | উত্তরা রুটের বাস কখন ছাড়ে | IIT-2026-103 | bangla | yes |
| s005 | re-evaluation er fee koto taka | IIT-2026-110 | banglish | yes |
| s006 | internship final report kobe jama dite hobe | IIT-2026-100 | banglish | yes |
| s007 | what is happening on 9 January 2027 | IIT-2026-090 | date | yes |
| s008 | 7th semester CSE 4103 midterm room | IIT-2026-088 | stale | yes (would be lost with drop_superseded) |
| s009 | মেধা বৃত্তির জন্য কত সিজিপিএ লাগবে | IIT-2026-131 | bangla→english | **no** |
| s010 | CSE 4116 lab final exam date | IIT-2026-130 | table | yes |

Labels were checked by hand against `data/notices.jsonl`. s008 says "7th semester" because 2025 midterm schedules (111, 199) also list CSE 4103. s009 is labelled 131 only, because the many 2025-26 scholarship notices are last year's.

The one(s) my final config still gets wrong, and why:
- **s009**: a Bangla question about an English notice. BM25 has no shared words. Dense would need to link মেধা বৃত্তি / সিজিপিএ to "merit scholarship" / "CGPA", and it ranks Bangla notices that share words like "জন্য" or "টাকা" (107, 105, 064) higher. Ten near-duplicate 2025-26 scholarship notices also crowd the English side. It is the same failure as q015 (also 131).
- **s002**: no notice exists, but hybrid always returns its 10 nearest chunks, so no-answer is 0.00. This is the cost of D3.

## My own test

In `tests/test_examples.py`:

1. **`test_partly_superseded_midterm_schedule_is_still_found`** (2 cases: CSE 4101, CSE 4103) asserts IIT-2026-088 is in the top 10. Written before deciding D4. It passed with `drop_superseded: false` and **failed for both cases when I set `drop_superseded: true`**, which is the evidence for D4. It now stops anyone from turning that switch on without seeing what it breaks.
2. **`test_official_midterm_notice_outranks_club_notice`**: "CSE 4115 midterm cancelled?" must rank 117 first and 155 below it. It **failed** on bm25 and on hybrid, and no config option fixed it, so it is marked `xfail(strict=True)` with the reason. If a later change fixes the ranking, the test XPASSes, CI goes red, and the marker has to be removed on purpose.
3. Turned on the starter **bangla slice gate** (MIN 0.90): hybrid kept bangla recall at 1.00 where dense alone dropped it to 0.83, so this protects that choice.

`tests/test_permission.py` is unchanged and passes. `BASELINE` in `tests/test_retrieval_gate.py` is now **0.889** (final config, 60 questions). Final `pytest -q`: 13 passed, 1 xfailed.

## Final result

Final config: `tokenizer: stem, chunker: heading, add_title: false, retriever: hybrid, drop_superseded: false`.

On the original 50 questions, `python -m retrieval.report --compare baseline`:

```
questions 50   Recall@10 0.89 (+0.13)   MRR 0.72 (+0.05)   no-answer 0.00 (-0.60)   stale 0.11 (+0.04)   14.4 ms/query

slice              n          recall             MRR
bangla             6    1.00 (+0.00)    0.92 (+0.08)
bangla→english     6    0.33 (+0.33)    0.25 (+0.25)
banglish           5    0.80 (+0.20)    0.54 (+0.04)
course_code        5    1.00 (+0.00)    0.73 (-0.03)
date               5    1.00 (+0.60)    0.42 (+0.15)
english            8    1.00 (+0.00)    0.94 (-0.06)
permission         3    1.00 (+0.00)    1.00 (+0.00)
stale              3    1.00 (+0.00)    1.00 (+0.00)
table              4    1.00 (+0.00)    0.88 (+0.00)
```

On all 60 questions, against the baseline config re-measured on the same 60 (`--compare baseline60`):

```
questions 60   Recall@10 0.89 (+0.11)   MRR 0.73 (+0.05)   no-answer 0.00 (-0.50)   stale 0.11 (+0.06)   14.6 ms/query

slice              n          recall             MRR
bangla             8    1.00 (+0.00)    0.94 (+0.06)
bangla→english     7    0.29 (+0.29)    0.21 (+0.21)
banglish           7    0.86 (+0.14)    0.67 (+0.03)
course_code        5    1.00 (+0.00)    0.73 (-0.03)
date               6    1.00 (+0.50)    0.43 (+0.17)
english            9    1.00 (+0.00)    0.94 (-0.06)
permission         3    1.00 (+0.00)    1.00 (+0.00)
stale              4    1.00 (+0.00)    1.00 (+0.00)
table              5    1.00 (+0.00)    0.77 (+0.03)
```

Remaining misses: q015, q016, q017, q019 (bangla→english), q024 (Banglish "bijoy dibosh", no shared words with the Bangla notice), s009.

Trade-offs I accept: recall +0.13 and date/Banglish/cross-language gains, in exchange for losing abstention (no-answer 0.00), a slightly higher stale rate, ~14 ms/query and a model download in CI.

## Agent log

| What I asked the agent for | Test or number I checked first | What I checked after |
|----------------------------|--------------------------------|----------------------|
| Run baseline report and pytest | — | Recall 0.76 / MRR 0.67; 10 passed. Saved as `results/baseline.json` |
| Run D1 options (words, stem, ngrams) | Baseline numbers | Per-slice deltas, no-answer and stale; chose stem, edited config |
| Run D2 options on top of stem | D1 numbers (0.77) | heading +0.06 recall; add_title hurt stale MRR / no-answer; chose heading |
| Install dense deps, run dense and hybrid | bangla→english 0.00, 0.4 ms/query | hybrid 0.89 recall, bangla kept at 1.00; chose hybrid |
| Read the supersedes pairs in notices.jsonl | — | 117 only replaces the CSE 4115 line of 088 |
| Write D4 test (088 must stay findable for CSE 4101 / 4103) | Test written first | Passed with false, failed both cases with `drop_superseded: true` |
| Run D4 with --misses | My D4 test | `true` loses q031, stale 0.11 → 0; chose false |
| Write club-notice test (117 must outrank 155) | Test written first | Failed on bm25 and hybrid; no config fixes it, so strict xfail + paragraph |
| Draft 10 new questions; check labels against notices | grep for each key term to find competing notices | Fixed s008 ("7th semester") and s009 (131 only); 8/10 found, s002 and s009 miss |
| Update gate BASELINE to final Recall@10 | `python -m retrieval.report` = 0.889 | `pytest -q`: 13 passed, 1 xfailed; pushed, CI on GitHub Actions |
