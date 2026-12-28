"""Predict image size from repeat statistics without calling the compiler."""
from collections import Counter, defaultdict


def describe(raw):
    # A repeated run tends to add a back edge to the set of event pairs.
    # Adjacent duplicates and blocked LOOP tails can skew this estimate.
    base = 1 + len(set(zip(raw, raw[1:])))
    last = {}
    gap = 0
    blocked = 0
    for i, word in enumerate(raw):
        prev = last.get(word)
        last[word] = i
        distance = i - prev if prev is not None else 0
        if distance and distance != gap:
            tail = raw[i - 1]
            if tail & 0x300300 or tail >> 10 == 0:
                blocked += 1
        gap = distance
    return base, min(blocked, 3)


class SizeModel:
    """Empirical distribution of compiler size errors by blocked-run count."""

    def __init__(self):
        self.groups = defaultdict(Counter)
        self.global_counts = Counter()

    def learn(self, raw, size):
        base, group = describe(raw)
        self.groups[group][size - base] += 1
        self.global_counts[size - base] += 1

    def score(self, raw, low=61, high=64):
        base, group = describe(raw)
        counts = self.groups.get(group) or self.global_counts
        if not counts:
            raise ValueError("Need training examples")
        return sum(counts[n - base] for n in range(low, high + 1)) / counts.total()
