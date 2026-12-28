#!/bin/sh
set -eu
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python examples.py
python verify.py
python assemble.py
iverilog -g2012 -s tb -o "$work"/pinseq src/project.v test/benches/tb.sv
vvp "$work"/pinseq
iverilog -g2012 -s stress -o "$work"/stress src/project.v test/benches/stress.sv
vvp "$work"/stress
python examples.py rx > receive.hex
test "$(wc -l < receive.hex)" -eq 9
iverilog -g2012 -s drift -o "$work"/drift src/project.v test/benches/drift.sv
vvp "$work"/drift
python -m unittest discover -s test -p 'unit_*.py'
python ml/boundary.py --rtl
