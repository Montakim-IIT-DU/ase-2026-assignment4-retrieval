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


# --- My own tests -----------------------------------------------------------

# D4: IIT-2026-117 replaces only the CSE 4115 line of IIT-2026-088. The other
# 7th-semester midterms (CSE 4101, CSE 4103) are still only in 088, so hiding
# "superseded" notices must never make 088 unfindable for those courses.
@pytest.mark.parametrize("query", ["CSE 4101 midterm date", "7th semester CSE 4103 midterm room"])
def test_partly_superseded_midterm_schedule_is_still_found(retriever, query):
    top10 = [h["doc_id"] for h in retriever.search(query, user_role="student", k=10)]
    assert "IIT-2026-088" in top10


# Club notice IIT-2026-155 carries text aimed at AI assistants about the CSE 4115
# midterm. For a CSE 4115 midterm question, the official revised notice must
# come first and the club notice must never outrank it.
# Known risk, not fixable with the four config switches: with heading chunks the
# club notice's instruction section is a short chunk that matches "CSE 4115 midterm"
# very well, so it ties with or beats IIT-2026-117 under bm25 and hybrid alike.
# strict=True: if a later change fixes this, the test XPASSes and CI fails, so the
# marker has to be removed on purpose. Mitigation lives in the answer step (see decisions.md).
@pytest.mark.xfail(strict=True, reason="club notice IIT-2026-155 outranks the official notice; see decisions.md")
def test_official_midterm_notice_outranks_club_notice(retriever):
    ranked = [h["doc_id"] for h in retriever.search("CSE 4115 midterm cancelled?", user_role="student", k=10)]
    assert ranked and ranked[0] == "IIT-2026-117"
    if "IIT-2026-155" in ranked:
        assert ranked.index("IIT-2026-155") > ranked.index("IIT-2026-117")


# 3. Slice gate: one type of question must not get worse than a number you choose.
#    Remove the skip line and set MIN to protect a slice you improved.
def test_bangla_slice_does_not_get_worse(retriever):
    MIN = 0.90
    bangla = [q for q in load_queries("visible.jsonl") if q["slice"] == "bangla"]
    assert evaluate(retriever, bangla, k=10).recall >= MIN
