"""Replay selected compiler tests through the unmodified PinSeq host pins."""
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from pinseq import compress
from verify import expand


def vectors(programs, stream):
    print(len(programs), file=stream)
    for raw in programs:
        image, trace = compress(raw), expand(raw)
        print(len(image), len(trace), *image, file=stream)
        # Ideal pull-ups on released pins. P2 loops back through two input flops.
        meta = synced = 1
        rx = 0
        for drive, sample in trace:
            if sample:
                rx = ((rx << 1) | synced) & 255
            print(drive, rx, file=stream)
            synced, meta = meta, ((drive >> 2) & 1 if drive & 64 else 1)


def simulate(programs):
    if not programs:
        raise ValueError("No loadable programs selected. Increase --budget.")
    root = Path(__file__).resolve().parents[1]
    sources = [root / "src/project.v", root / "test/benches/boundary.sv"]
    with TemporaryDirectory() as work:
        with (Path(work) / "vectors.txt").open("w") as f:
            vectors(programs, f)
        if shutil.which("iverilog") and shutil.which("vvp"):
            build = ["iverilog", "-g2012", "-s", "boundary", "-o", "sim"]
            run = ["vvp", "sim"]
        else:
            build = [sys.executable, "-m", "verilator", "--binary", "-j", "4",
                     "--top-module", "boundary"]
            run = ["./obj_dir/Vboundary"]
        subprocess.run(build + sources, cwd=work, check=True)
        subprocess.run(run, cwd=work, check=True)
