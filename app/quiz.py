"""Custom MDCAT test generator (rule-based part of the Quiz Service)."""
import random

BANK = {
    "biology":   [("Powerhouse of the cell?", "mitochondria")] * 6,
    "chemistry": [("Atomic number of carbon?", "6")] * 6,
    "physics":   [("SI unit of force?", "newton")] * 6,
    "english":   [("Antonym of 'ancient'?", "modern")] * 6,
}


def generate_test(subjects, n_questions, seed=None):
    if not subjects:
        raise ValueError("At least one subject required")
    for s in subjects:
        if s not in BANK:
            raise ValueError(f"Unknown subject {s}")
    if n_questions < 1:
        raise ValueError("n_questions must be >= 1")
    pool = [(s, q, a) for s in subjects for q, a in BANK[s]]
    if n_questions > len(pool):
        raise ValueError("Not enough questions in bank")
    rng = random.Random(seed)
    return rng.sample(pool, n_questions)


def score_test(answers, key):
    if len(answers) != len(key):
        raise ValueError("Answer length mismatch")
    correct = sum(1 for a, k in zip(answers, key) if a.strip().lower() == k.lower())
    return round(100 * correct / len(key), 1)
