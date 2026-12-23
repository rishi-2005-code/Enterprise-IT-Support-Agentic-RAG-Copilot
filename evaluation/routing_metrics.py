"""Evaluate labeled routing decisions without calling a model or external search."""
from collections import Counter

def evaluate(rows):
    counts = Counter()
    for expected, actual, private_only, external_used in rows:
        if expected not in {"private", "public", "abstain"} or actual not in {"private", "public", "abstain"}:
            raise ValueError("invalid route")
        counts["cases"] += 1
        counts["correct"] += int(expected == actual)
        counts["private_external_violations"] += int(private_only and external_used)
        counts[f"{expected}->{actual}"] += 1
    return dict(counts)

if __name__ == "__main__":
    result = evaluate([("private", "public", True, True), ("abstain", "abstain", False, False)])
    assert result["correct"] == 1
    assert result["private_external_violations"] == 1
    print("Synthetic routing checks passed")
