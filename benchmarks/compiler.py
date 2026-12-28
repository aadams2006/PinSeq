"""Compare with a local v1.0.0 pinseq.py. See benchmarks/README.md."""
import importlib.util
import random
import statistics
import sys
import time
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pinseq import compress, event
from ml.boundary import waveform


def outcome(fn, program):
    try:
        return fn(program)
    except ValueError as exc:
        return str(exc)


def compare(old):
    rng = random.Random(20261228)
    alphabet = [event(1), event(2), event(3, sample=True), event(2, scl=True)]
    cases = [list(p) for n in range(7) for p in product(alphabet, repeat=n)]
    cases += [[event(2)] * n for n in (255, 256, 257)]
    cases += [[event(2, level=b), event(4)] * 12 for b in (0, 1)]
    cases += [[-1], [1 << 22]]
    batches = {
        "mixed": [waveform(rng) for _ in range(500)],
        "periodic": [[event(6, 1, 1), event(6, 1)] * 32 for _ in range(100)],
        "unique": [[event(i, 1, b) for i in range(1, 65)] for b in range(16)] * 32,
    }
    for batch in batches.values():
        cases.extend(batch)
    for i, raw in enumerate(cases):
        if outcome(old, raw) != outcome(compress, raw):
            raise AssertionError(f"Different result on case {i}: {raw}")
    print(f"{len(cases)} equivalent results, including rejections")
    for name, batch in batches.items():
        samples = {old: [], compress: []}
        for trial in range(7):
            for fn in list(samples)[::(-1)**trial]:
                start = time.perf_counter()
                for raw in batch:
                    outcome(fn, raw)
                samples[fn].append(time.perf_counter() - start)
        before, after = map(statistics.median, samples.values())
        print(f"{name:10} {len(batch):4} inputs  {before*1000:.2f} -> "
              f"{after*1000:.2f} ms  {before/after:.2f}x")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python benchmarks/compiler.py PATH_TO_BASELINE.py")
    spec = importlib.util.spec_from_file_location("baseline", sys.argv[1])
    baseline = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(baseline)
    compare(baseline.compress)
