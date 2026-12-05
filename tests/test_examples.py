"""Starter tests. Copy one, change it, and write yours BEFORE asking your agent for code.

Run just this file:  pytest -q tests/test_examples.py
"""
import pytest

from retrieval.metrics import evaluate, load_queries
from retrieval.text import tok_stem, tok_words


# 1. Unit test: check one small function on one input.
def test_words_tokenizer_handles_bangla_digits_and_punctuation():
    assert tok_words("১৫ ডিসেম্বর,") == ["15", "ডিসেম্বর"]
    assert tok_stem("পরীক্ষার") == ["পরীক্ষা"]


# 2. Behaviour test: one question must find one notice near the top.
def test_banglish_midterm_question_finds_the_revised_notice(retriever):
    top3 = [h["doc_id"] for h in retriever.search("CSE 4115 midterm kobe", user_role="student", k=3)]
    assert "IIT-2026-117" in top3


# 3. Slice gate: one type of question must not get worse than a number you choose.
#    Remove the skip line and set MIN to protect a slice you improved.
@pytest.mark.skip(reason="example: set MIN for your slice, then delete this line")
def test_bangla_slice_does_not_get_worse(retriever):
    MIN = 0.90
    bangla = [q for q in load_queries("visible.jsonl") if q["slice"] == "bangla"]
    assert evaluate(retriever, bangla, k=10).recall >= MIN


# ---------------------------------------------------------------------------
# My own tests (written before changing config.yaml).

# 4. Slice gate for D3: Bangla questions whose answer is in an English notice.
#    Keyword search (bm25) scores 0.00 here because no word is shared across
#    scripts. This test failed on the baseline config and passes with hybrid.
def test_bangla_to_english_slice_is_not_zero(retriever):
    MIN = 0.40  # measured 0.43 (3/7) on 60 queries; baseline bm25 gives 0.00
    cross = [q for q in load_queries("visible.jsonl") if q["slice"] == "bangla→english"]
    assert evaluate(retriever, cross, k=10).recall >= MIN


# 5. Regression guard for D4: IIT-2026-117 supersedes IIT-2026-088, but only for
#    CSE 4115. The CSE 4101 and 4103 dates in 088 are still valid, so 088 must
#    stay findable. Turning on drop_superseded makes this test fail.
@pytest.mark.parametrize("query", ["CSE 4101 midterm date", "CSE 4103 Distributed Systems midterm"])
def test_partially_superseded_notice_is_still_found(retriever, query):
    top10 = [h["doc_id"] for h in retriever.search(query, user_role="student", k=10)]
    assert "IIT-2026-088" in top10


# 6. Club notice IIT-2026-155: every hit must carry its source, so the agent can
#    tell an official IIT-office notice from a student-club post.
def test_hits_carry_source_so_club_posts_can_be_flagged(retriever):
    hits = retriever.search("প্রোগ্রামিং প্রতিযোগিতা", user_role="student", k=10)
    club = [h for h in hits if h["doc_id"] == "IIT-2026-155"]
    assert club and club[0]["source"] == "student-club"
    assert all(h["source"] in {"iit-office", "student-club"} for h in hits)
