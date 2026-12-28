"""Optional ML-guided PinSeq compiler tests. Run from the repository root:

    python3 -B ml/boundary.py
    python3 -B ml/boundary.py --seed 42 --budget 80 --exact
    python3 -B ml/boundary.py --rtl

Python 3.11+ with the standard library. Optional RTL replay requires Icarus
or pip-installed Verilator. Compare a learned size-error distribution with
15-NN and three baselines. Training uses real compiler outcomes.
The held-out pool is ranked before compilation. Compare equal selection
budgets after training, including a simple distinct-event heuristic.

Hits measure test concentration, not RTL coverage, bugs or runtime savings.
All accepted images are checked against the original per-clock trace.
Overflow counts are compiler responses, not independent proofs of optimality.
Generated programs exclude external waits and conditional branches.
"""
import argparse
import random
import re
import sys
from heapq import nsmallest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pinseq import compress, event
from verify import expand
from ml.size_model import SizeModel


def waveform(rng):
    def pulse():
        return event(rng.randint(1, 12), rng.randrange(16), rng.randrange(16),
                     sample=rng.random() < 0.15)

    raw = [pulse() for _ in range(rng.randint(20, 65))]
    for _ in range(rng.randint(1, 4)):
        block = [pulse() for _ in range(rng.randint(1, 7))]
        raw.extend(block * rng.randint(2, 6))
    return raw


def features(raw):
    # Only pre-compilation information. Count distinct edges in the sequence
    # as well as events to distinguish repeated runs from scattered duplicates.
    return len(set(raw)), len(set(zip(raw, raw[1:]))), len(raw) / 10


def measure(raw):
    try:
        image = compress(raw)
    except ValueError as exc:
        match = re.fullmatch(r"Invalid image \((\d+) words\)", str(exc))
        if not match or int(match[1]) <= 64:
            raise
        return int(match[1])
    if not 1 <= len(image) <= 64 or expand(raw) != expand(image):
        raise AssertionError(f"Bad compilation for {raw!r}: {image!r}")
    return len(image)


def check(raw):
    size = measure(raw)
    return size if size <= 64 else None


def hit(size):
    return size is not None and 61 <= size <= 64


def predict(point, training):
    x, y, z = point

    def distance(row):
        (a, b, c), _ = row
        return (a-x)**2 + (b-y)**2 + (c-z)**2

    neighbors = nsmallest(15, training, key=distance)
    return sum(label for _, label in neighbors) / len(neighbors)


def run(seed, budget, exact=False, rtl=False):
    rng = random.Random(seed)
    training = []
    model = SizeModel()
    low = 64 if exact else 61
    for _ in range(600):
        raw = waveform(rng)
        size = measure(raw)
        model.learn(raw, size)
        training.append((features(raw), low <= size <= 64))
    print(f"Seed {seed}, target {low}-64, training hits {sum(y for _, y in training)}/600")
    pool = [waveform(rng) for _ in range(1200)]
    points = list(map(features, pool))
    indices = list(range(len(pool)))
    rng.shuffle(indices)
    center = (low + 64) / 2
    selections = {
        "random": indices[:budget],
        "distinct": sorted(indices, key=lambda i: abs(points[i][0] - center))[:budget],
        "edge rule": sorted(indices, key=lambda i: abs(points[i][1] + 1 - center))[:budget],
        "residual": sorted(indices, key=lambda i: model.score(pool[i], low),
                           reverse=True)[:budget],
        "15-NN": sorted(indices, key=lambda i: predict(points[i], training),
                        reverse=True)[:budget],
    }
    stats = {}
    results = {}
    print("method      tested    61-64    exact 64    overflow")
    for name, chosen in selections.items():
        for i in chosen:
            if i not in results:
                results[i] = check(pool[i])
        sizes = [results[i] for i in chosen]
        stats[name] = sum(map(hit, sizes))
        print(f"{name:10} {budget:7} {stats[name]:8}"
              f" {sizes.count(64):11} {sizes.count(None):11}")
    print("Loadable held-out traces checked:", sum(s is not None for s in results.values()), flush=True)
    if rtl:
        from ml.replay import simulate
        simulate([pool[i] for i in selections["residual"] if results[i] is not None])
    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seed", type=int, default=20261224)
    parser.add_argument("--budget", type=int, default=100)
    parser.add_argument("--exact", action="store_true", help="rank for exactly 64 words")
    parser.add_argument("--rtl", action="store_true", help="simulate accepted residual picks")
    args = parser.parse_args()
    if not 1 <= args.budget <= 1200:
        parser.error("budget must be between 1 and 1200")
    if not __debug__:
        parser.error("run without -O to keep trace model assertions enabled")
    run(args.seed, args.budget, args.exact, args.rtl)
