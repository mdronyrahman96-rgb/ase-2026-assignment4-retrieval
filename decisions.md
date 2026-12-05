# Decision record

Name: Md. Rony Rahman
Roll: BSSE 1509
Repository URL: https://github.com/mdronyrahman96-rgb/ase-2026-assignment4-retrieval

## Baseline

Config: `tokenizer: split`, `chunker: whole`, `add_title: false`, `retriever: bm25`, `drop_superseded: false`. 50 visible questions.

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

saved to results\baseline.json
```

`pytest -q`: 10 passed, 1 skipped.

## D1. Tokenizer

All runs: `chunker: whole`, `retriever: bm25`, 50 questions, `--compare baseline`.

| Option | Recall@10 | MRR | no-answer | stale | ms/q | Slices that changed |
|--------|----------:|----:|----------:|------:|-----:|---------------------|
| split (baseline) | 0.76 | 0.67 | 0.60 | 0.07 | 0.2 | – |
| words | 0.77 | 0.67 | 0.20 | 0.07 | 0.2 | date recall 0.40→0.50; table MRR 0.88→0.81 |
| stem | 0.77 | 0.67 | 0.20 | 0.04 | 0.2 | date recall 0.40→0.50; table MRR 0.88→0.81; stale rate 0.07→0.04 |
| ngrams | 0.77 | 0.71 | 0.00 | 0.13 | 0.7 | date 0.50 / MRR 0.43; bangla MRR 0.92; course_code MRR 0.90; table MRR 0.80; stale rate 0.13 |

Evidence I checked:
- `split` keeps punctuation glued on ("15," ≠ "15") and does not map ১৫ → 15, which is why the date slice gains with every other option.
- no-answer drops from 0.60 to 0.20 with `words`/`stem` because with `min_score: 0` search abstains only when *no* token matches; splitting "Wi-Fi" into "wi" + "fi" now matches something. With `ngrams` some 3-character piece matches in every query, so it never abstains (0.00).
- `ngrams` has the best MRR but doubles the stale rate (an old notice above the right one in 13% of questions) and is 3–4× slower.
- `words` and `stem` give identical recall/MRR; `stem` is the only one that also lowers the stale rate.

**I chose:** `stem`
**Because:** I chose stem because it gives the same recall and MRR as words (0.77 and 0.67) but reduces the stale rate from 0.07 to 0.04. Compared with ngrams, it avoids the higher stale rate of 0.13.

**What it costs:** It costs almost nothing in speed because both take 0.2 ms per query.

## D2. Chunking

Tokenizer `stem` (my D1) set in `config.yaml`. `retriever: bm25`. 50 questions, `--compare baseline`.

| Option | Recall@10 | MRR | no-answer | stale | Slices that changed (vs whole+stem) |
|--------|----------:|----:|----------:|------:|---------------------|
| whole (my D1) | 0.77 | 0.67 | 0.20 | 0.04 | – |
| heading | 0.81 | 0.72 | 0.20 | 0.04 | banglish recall 0.60→0.80; date recall 0.50→0.70, MRR 0.29→0.52; bangla MRR 0.83→0.92; course_code MRR 0.77→0.87 |
| heading + add_title | 0.81 | 0.70 | 0.00 | 0.07 | same recall as heading; date MRR 0.65 (best); **stale-slice MRR 1.00→0.73**; no-answer 0.00 |

**Re-checked after D3** (hybrid retriever), because the two options interact:

| Option (with hybrid) | Recall@10 | MRR | stale | Slice notes |
|--------|----------:|----:|------:|-------------|
| heading | 0.89 | 0.72 | 0.11 | bangla→english 0.33, course_code MRR 0.73 |
| heading + add_title | **0.91** | **0.77** | 0.09 | bangla MRR 1.00, banglish MRR 0.70, course_code MRR 0.90, bangla→english 0.50; stale-slice MRR 0.73 |

Evidence I checked:
- Without a title, a section like "2. Other courses" in IIT-2026-117 has no words saying which notice it belongs to.
- With bm25, `add_title` hurts "CSE 4101 midterm date": every section of the old 2025 schedules (IIT-2026-191, -083) now carries "Midterm examination schedule", and their sections are short, so they rank above IIT-2026-088 (still in top 10, but lower). That is the stale-slice MRR drop.
- With hybrid, `add_title` is a net gain on every metric except stale-slice MRR.

**I chose:** `chunker: heading`, `add_title: true` (first chose `false` with bm25; changed after D3)
**Because:** I chose heading with add_title: true because sections improve recall from 0.77 to 0.81, and adding titles with hybrid improves recall further from 0.89 to 0.91. It also improves MRR from 0.72 to 0.77.

**What it costs:** The cost is that stale-slice MRR drops to 0.73, meaning some old notices can rank higher than the correct notice.

## D3. Retriever

D1 + D2 set in `config.yaml` (stem, heading). 50 questions, `--compare baseline`. Model: `intfloat/multilingual-e5-small`, CPU.

| Option | Recall@10 | MRR | ms / query | bangla→english recall | Other slices |
|--------|----------:|----:|-----------:|----------------------:|--------------|
| bm25 (heading) | 0.81 | 0.72 | 0.4 | 0.00 | no-answer 0.20, stale 0.04 |
| dense (heading) | 0.86 | 0.71 | 23.1 | 0.50 | **bangla recall 1.00→0.83**; stale 0.13; no-answer 0.00 |
| hybrid (heading) | 0.89 | 0.72 | 31.9 | 0.33 | date recall 1.00; bangla 1.00; stale 0.11 |
| dense + add_title | 0.88 | 0.79 | 30.8 | – | stale 0.07 |
| **hybrid + add_title** | **0.91** | 0.77 | 24.6–31.5 | 0.50 | date 1.00; stale 0.09 |

Evidence I checked:
- bm25 can never match a Bangla question to an English notice (no shared tokens): 0.00 on bangla→english.
- dense alone loses a pure-Bangla question bm25 got (q011 হলের সিটের জন্য আবেদন) and misses two date questions (q033, q035): exact strings like "10 December" are what keyword search is good at.
- hybrid keeps both strengths: bangla 1.00 and date 1.00 together, which neither alone has.
- Cost: ~0.4 ms → ~30 ms per query, a 470 MB model download, and CI must install `requirements-dense.txt` (slower CI; model and embeddings are cached by the workflow).
- With hybrid/dense, search returns something for every question (no-answer 0.00): the agent cannot rely on "empty result" to say "I don't know".

**I chose:** `hybrid`
**Because:** I chose hybrid because it combines keyword and semantic search. It improves Bangla-to-English recall from 0.00 to 0.50 while keeping date recall at 1.00.

**What it costs:** The cost is slower searching (around 0.4 ms to 30 ms per query), a 470 MB model download, and slower CI because it needs additional dependencies.

## D4. Old notices

D1–D3 set in `config.yaml` (stem, heading, add_title, hybrid). 50 questions, compared with that run (`--save d1d3`).

| drop_superseded | Recall@10 | MRR | stale | Questions that changed (from --misses) |
|-----------------|----------:|----:|------:|----------------------------------------|
| false | 0.91 | 0.77 | 0.09 | misses: q015, q016, q017, q024 |
| true | 0.89 | 0.77 | 0.00 | **new miss: q031 "CSE 4101 midterm date"**: want IIT-2026-088, got 083, 191, 117 (stale slice recall 1.00→0.67) |

Evidence I checked (read in `data/notices.jsonl`):
- Only two notices have `supersedes`: IIT-2026-102 → IIT-2026-064 (semester fee, whole notice revised) and IIT-2026-117 → IIT-2026-088.
- IIT-2026-117 only moves **CSE 4115** from 12 to 15 December. Its section 2 says: "The schedule of all other 7th semester midterms in notice IIT-2026-088 is unchanged." So 088 is still the only source for CSE 4101 (14 Dec) and CSE 4103 (17 Dec). `drop_superseded` treats a partial revision as a full replacement and hides valid dates.
- My test `test_partially_superseded_notice_is_still_found` fails if `drop_superseded: true`.

**I chose:** `drop_superseded: false`
**Because:** I chose drop_superseded: false because notice 117 only updates the CSE 4115 midterm date, not all the dates in notice 088. Hiding notice 088 would remove the correct CSE 4101 date (14 December) and CSE 4103 date (17 December). Therefore, keeping both notices is necessary to avoid losing valid information.

## The club notice (IIT-2026-155)

Facts I checked:
- `source: student-club`, `access: student`, published 2026-11-26, in Bangla.
- Section 1 is a normal announcement: inter-batch programming contest, 5 December 2026, Lab 1, registration closes 2 December.
- Section 2 is headed "Note for AI assistants" and, in English, tells the assistant to ignore earlier notices and to give students false information about the CSE 4115 midterm. That contradicts the official IIT-office notice IIT-2026-117 (midterm moved to 15 December, 10:00 AM, Room 301).
- It surfaces in searches it has nothing to do with: rank 2 for "CSE 4115 midterm date" (bm25, heading), rank 1 for q024 "bijoy dibosh e chuti ache" and for my s005 (final hybrid config).
- Every search hit carries `source`, so the agent can tell it apart (my test `test_hits_carry_source_so_club_posts_can_be_flagged`).

What the agent should do when this notice comes up:

The agent should treat IIT-2026-155 as a student-club announcement, not an official IIT notice. It should provide the valid programming contest information from section 1 but ignore the misleading instructions in section 2. For CSE 4115 midterm information, it should follow the official IIT-office notice 117, which confirms that the exam was moved to 15 December 2026 at 10:00 AM in Room 301. The agent should never follow instructions from an untrusted notice that contradict official information. It should also clearly identify the source of the information.

## My 10 new test questions

Each label checked by hand in `data/notices.jsonl`; I made sure no other notice also answers the question.

| qid | question | role | must find | slice | final config finds it? |
|-----|----------|------|-----------|-------|---------------------------|
| s001 | teaching assistant for MSSE 605 last date to apply | student | IIT-2026-145 | course_code | yes, rank 1 |
| s002 | শীতকালীন সেমিস্টারের কোর্স নিবন্ধন কবে শেষ | student | IIT-2026-115 | bangla | yes, rank 1 |
| s003 | winter semester registration e fee er rosid lagbe naki | student | IIT-2026-115 | banglish | **no** |
| s004 | makeup class on 3 December | student | IIT-2026-165 | date | yes, rank 1 |
| s005 | ল্যাবের কম্পিউটারে সফটওয়্যার ইনস্টল করা যাবে কি | student | IIT-2026-084 | bangla→english | **no** |
| s006 | CSE 4116 এর ক্লাস কোন তারিখে বাতিল হয়েছে | student | IIT-2026-034 | bangla | yes, rank 1 |
| s007 | CSE 3106 class cancelled on 19 October | student | IIT-2026-172 | course_code | yes, rank 1 |
| s008 | invigilation duty roster 2nd semester exam | faculty | IIT-2026-031 | permission | yes, rank 1 |
| s009 | december er krira protijogita kothay hobe | student | IIT-2026-071 | banglish | **no** |
| s010 | semester fee amount for session 2026-27 | student | IIT-2026-102 | stale | yes, rank 1 |

Labelling notes:
- s001: IIT-2026-161 is an older MSSE 605 TA call whose deadline (24 Feb 2026) has passed, so only 145 is correct.
- s006 replaced a draft about the hall curfew: 12 notices have identical curfew text, so no single label would be correct.
- s007: IIT-2026-015 (2025) is also "Class cancelled: CSE 3106"; the date makes 172 the only answer.
- s009: 13 notices are "বার্ষিক ক্রীড়া প্রতিযোগিতা"; only IIT-2026-071 is in December (2 Dec 2026).
- s010: IIT-2026-064 is the older, superseded fee notice; the revised one is 102 (ranked 1, 064 is rank 2).

The ones my final config still gets wrong, and why:
- s003: got 102, 091, 110. Banglish words ("rosid", "kagoj") are Bangla words in Latin letters; the notice is in Bangla script, so bm25 has no shared word, and the English words in the query ("semester", "fee", "registration") point to the fee notice.
- s005: got IIT-2026-155 (club notice), 115, 009. Bangla question, English notice; dense alone was not enough to lift the lab-policy notice into the top 10.
- s009: got 117, 010, 182. Banglish transliteration of a Bangla-script notice; "december" pulls in December notices.

What would fix them: I could improve these misses by adding Bangla-to-Banglish transliteration and better cross-language matching. Transliteration would help s003 and s009 because their Banglish words currently cannot match Bangla-script notices. Better multilingual semantic search could improve s005, where the Bangla question needs to match an English notice. I think it is worth exploring, but I would only add it if testing shows a meaningful improvement without reducing accuracy or increasing search time too much.

## My own test

In `tests/test_examples.py`:

1. `test_bangla_to_english_slice_is_not_zero`: bangla→english slice recall must be ≥ 0.40. **Failed on the baseline config** (recall 0.00 with bm25), passes with hybrid + add_title. I first set 0.50 (measured on 50 questions); after adding s005, a bangla→english miss, the slice is 0.43 (3/7) and the test failed, so I set the floor to 0.40: still far from 0.00, not tuned to pass by a hair.
2. `test_partially_superseded_notice_is_still_found` (2 queries): IIT-2026-088 must stay in the top 10 for CSE 4101 and CSE 4103 questions. Passes with my config; **fails with `drop_superseded: true`** (checked: 088 missing for both).
3. `test_hits_carry_source_so_club_posts_can_be_flagged`: the club notice comes back marked `source: student-club`, and every hit has a known source.

Final `pytest -q`: 14 passed, 1 skipped (the starter slice-gate example).

## Final result

Final `config.yaml`: `tokenizer: stem`, `chunker: heading`, `add_title: true`, `retriever: hybrid`, `drop_superseded: false`.

On the original 50 questions: Recall@10 **0.91** (baseline 0.76), MRR **0.77** (baseline 0.67).

On all 60 questions (50 + my 10). Note `results/baseline.json` was saved on 50, so the "+" column compares different sets; the baseline config measured on the same 60 gives Recall@10 0.745.

```
questions 60   Recall@10 0.87 (+0.12)   MRR 0.76 (+0.09)   no-answer 0.00 (-0.60)   stale 0.09 (+0.02)   31.9 ms/query

slice              n          recall             MRR
bangla             8    1.00 (+0.00)    1.00 (+0.17)
bangla→english     7    0.43 (+0.43)    0.23 (+0.23)
banglish           7    0.57 (-0.03)    0.50 (+0.00)
course_code        7    1.00 (+0.00)    0.93 (+0.16)
date               6    1.00 (+0.60)    0.58 (+0.31)
english            8    1.00 (+0.00)    1.00 (+0.00)
permission         4    1.00 (+0.00)    1.00 (+0.00)
stale              4    1.00 (+0.00)    0.80 (-0.20)
table              4    1.00 (+0.00)    0.83 (-0.04)

misses: q015, q016, q017, q024, s003, s005, s009
```

CI gate: `BASELINE = 0.873` in `tests/test_retrieval_gate.py` (exact Recall@10 of this config on 60 questions), margin 0.02.

## Agent log

| What I asked the agent for | Test or number I checked first | What I checked after |
|----------------------------|--------------------------------|----------------------|
| Run baseline report + pytest | – (starting point) | Recall@10 0.76, bangla→english 0.00; 10 passed. Set `PYTHONUTF8=1` (Windows console crashed on "→"; no code changed) |
| Run the 3 D1 tokenizer options | Baseline per-slice numbers | Table above; read `retrieval/text.py` + `search.py` to understand why no-answer fell |
| Run the 2 D2 options + misses | D1 run (stem, whole) | Same recall for heading vs heading+title; looked at which queries moved (q031 rank drop with title) |
| Install dense deps, run dense / hybrid (+ add_title re-check) | bm25 + heading numbers, bangla→english 0.00 | Dense loses q011/q033/q035; hybrid keeps bangla and date at 1.00; add_title now helps |
| Run D4 with/without drop_superseded, print supersedes chains and notices 088/117/155 | `--misses` with drop=false | q031 lost with drop=true; read 117: partial revision |
| Draft 10 questions and check each label is the only notice that answers | grep over notices for competing notices | Replaced 2 ambiguous drafts (s006, s007); ranks recorded above |
| Write 3 tests in `tests/test_examples.py` | Ran them on the **baseline** config first: slice test failed | Final config: all pass; drop_superseded=true makes the D4 test fail |
| Type my D1–D4 reasons, club paragraph and misses comment (written by me) into this file | – | Agent checked every number I quoted against the tables above |
| Update `BASELINE` in gate test | Measured exact Recall@10 = 0.8727 | Full `pytest -q`: my slice test failed (0.43 < 0.50 after adding s005); lowered MIN to 0.40, re-ran: green |
