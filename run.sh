#!/bin/sh
set -eu
python3 assemble.py
python3 -m verilator --binary -j 4 --top-module tb src/project.v test/benches/tb.sv
./obj_dir/Vtb
