"""Emit one CSV row per independent seed for the default 61–64 target."""
import csv
import io
import sys
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ml.boundary import run

if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    names = ["random", "distinct", "edge rule", "15-NN", "residual"]
    writer.writerow(["seed", *names])
    for seed in range(101, 1011, 101):
        with redirect_stdout(io.StringIO()):
            counts = run(seed, 100)
        writer.writerow([seed, *(counts[key] for key in names)])
