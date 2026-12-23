# PinSeq

A 12 MHz programmable protocol engine targeting the Tiny Tapeout IHP CMOS5L shuttle. The Python assembler supplies timed pin changes to one Verilog datapath. See [engineering experiments](LOG.md), [pinout](info.yaml) and [CI](https://github.com/aadams2006/PinSeq/actions).

Run the directed tests with Python 3 on Linux, make and a C++20 compiler.

    python3 -m pip install verilator==5.54.0
    sh run.sh

Use five low-first chunks per 25-bit instruction. The original 20-bit time, sample and drive fields remain in the low bits. Physical validation is pending. See the commit history for the original prototype.

Apache-2.0. Based on [Tiny Tapeout's Verilog template](https://github.com/TinyTapeout/ttihp-verilog-template). ChatGPT assisted with architecture, implementation, testing, debugging and documentation.
