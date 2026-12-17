"""Custom MDCAT test generator (rule-based part of the Quiz Service)."""
import random

BANK = {
    "biology": [
        ("Powerhouse of the cell?", "mitochondria"),
        ("Site of photosynthesis in plant cells?", "chloroplast"),
        ("Molecule that carries genetic information?", "dna"),
        ("Basic structural unit of life?", "cell"),
        ("Pigment that makes blood red?", "haemoglobin"),
        ("Enzyme that digests starch in saliva?", "amylase"),
    ],
    "chemistry": [
        ("Atomic number of carbon?", "6"),
        ("Chemical symbol of sodium?", "na"),
        ("pH of a neutral solution at 25C?", "7"),
        ("Most abundant gas in the atmosphere?", "nitrogen"),
        ("Chemical formula of water?", "h2o"),
        ("Lightest element?", "hydrogen"),
    ],
    "physics": [
        ("SI unit of force?", "newton"),
        ("SI unit of electric current?", "ampere"),
        ("Speed of light is about 3 x 10^8 of which unit?", "m/s"),
        ("Quantity of matter in a body?", "mass"),
        ("SI unit of energy?", "joule"),
        ("SI unit of frequency?", "hertz"),
    ],
    "english": [
        ("Antonym of 'ancient'?", "modern"),
        ("Plural of 'child'?", "children"),
        ("Synonym of 'big'?", "large"),
        ("Past tense of 'go'?", "went"),
        ("Antonym of 'generous'?", "stingy"),
        ("Opposite of 'victory'?", "defeat"),
    ],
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
    if not key:
        raise ValueError("Answer key is empty")
    if len(answers) != len(key):
        raise ValueError("Answer length mismatch")
    correct = sum(1 for a, k in zip(answers, key) if a.strip().lower() == k.lower())
    return round(100 * correct / len(key), 1)
