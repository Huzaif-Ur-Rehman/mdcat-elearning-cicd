import pytest
from app.quiz import generate_test, score_test


def test_generate_requested_count():
    assert len(generate_test(["biology", "physics"], 4, seed=1)) == 4


def test_seed_is_deterministic():
    assert generate_test(["biology"], 3, seed=7) == generate_test(["biology"], 3, seed=7)


def test_unknown_subject():
    with pytest.raises(ValueError):
        generate_test(["history"], 2)


def test_score_all_correct():
    assert score_test(["a", "b"], ["a", "b"]) == 100.0


def test_questions_in_one_test_are_distinct():
    qs = [q for _, q, _ in generate_test(["biology", "physics"], 12, seed=3)]
    assert len(qs) == len(set(qs))


def test_score_empty_key_rejected():
    with pytest.raises(ValueError):
        score_test([], [])
