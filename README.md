# PinSeq

[![RTL and bounded checks](https://github.com/aadams2006/PinSeq/actions/workflows/test.yaml/badge.svg)](https://github.com/aadams2006/PinSeq/actions/workflows/test.yaml)
[![Tiny Tapeout](https://github.com/aadams2006/PinSeq/actions/workflows/gds.yaml/badge.svg)](https://github.com/aadams2006/PinSeq/actions/workflows/gds.yaml)
[![Datasheet](https://github.com/aadams2006/PinSeq/actions/workflows/docs.yaml/badge.svg)](https://github.com/aadams2006/PinSeq/actions/workflows/docs.yaml)

**A 64-word processor for timed digital I/O.** PinSeq runs UART, SPI, I²C, Manchester, LED and JTAG examples by changing the loaded program. Four pins can change direction and value on the same clock. Two synchronized inputs support sampling, level waits and clock stretching.

Designed for the [Jane Street protocol emulator ASIC competition](https://blog.janestreet.com/protocol-emulator-asic-competition/) at a nominal 12 MHz on 8×4 IHP CMOS5L tiles.

**[v1.0.0 hardware release](https://github.com/aadams2006/PinSeq/releases/tag/v1.0.0)** · [Physical build](https://github.com/aadams2006/PinSeq/actions/runs/52147120443) · [Programming manual](docs/programming.md) · [Datasheet](docs/info.md)

The release includes the submission archive, layout render, precheck reports and gate results. GDS generation, both gate tests and Tiny Tapeout precheck passed on commit `3b77766`. The compiler and test improvements on main use the same RTL.

## Repository map

| Task | Start here |
| --- | --- |
| Compile and load programs | [Examples](examples.py) · [Compiler](pinseq.py) · [Assembler](assemble.py) · [Host driver](host.py) |
| Inspect the chip | [RTL and physical configuration](src/) · [Pinout](info.yaml) |
| Run checks | [Regression](regress.sh) · [SystemVerilog benches](test/benches/) · [cocotb](test/test.py) · [Bounded checks](formal.py) |
| Explore ML and measurements | [Test selector](ml/boundary.py) · [Benchmarks](benchmarks/) · [Verification notes](docs/verification.md) |
| Follow design decisions | [Engineering log](LOG.md) · [Protocol contracts](docs/programming.md#protocol-contracts) |

## Try a program

Python 3.11 or newer is sufficient for compilation. No third-party packages or hardware are needed for the first three commands.

```sh
python3 examples.py
python3 examples.py read
python3 verify.py
```

For a custom signal, generate eight cycles of a 1 MHz square wave followed by low idle.

```python
from pinseq import event, compress

period = [event(6, oe=1, data=1), event(6, oe=1, data=0)]
image = compress(period * 8 + [event(1, oe=1)])
for word in image:
    print(f"{word:07x}")
```

The repeated part takes three words. The compiler takes one clock from the final low interval of each period and gives it to LOOP, which drives the same low level. That keeps the period at 12 clocks even across a taken jump. A final one-clock word leaves the pin low. [host.py](host.py) loads hex images using GPIO callbacks.

## Hardware

```mermaid
flowchart TD
    A[Host GPIO] --> B[Five-chunk loader]
    B --> C[64 × 25 word store]
    C --> D[Registered instruction]
    D --> E[Pin values and enables]
    D --> F[Duration and wait logic]
    G[P1 and P2 synchronizers] --> F
    G --> H[8-bit RX]
    F --> I[Next address and loop counter]
    H --> I
    I --> C
    J[Watchdog] --> K[Fault and pin release]
```

The host programs transactions before execution. Registering the current word keeps memory selection off the pin outputs. A count bounds fetches and protects uninitialized memory. One shared loop counter saves state and requires non-nested loops. Control words have explicit drive levels, so software owns the waveform even on a branch.

| Example | Demonstrated scope |
|---|---|
| UART | Single-byte TX with optional parity, separate eight-bit RX with center sampling |
| SPI | Single-byte controller in modes 0–3 with simultaneous input and output |
| I²C | Probe, single-byte read/write, ACK, NACK, SCL stretching, 100/400 kHz targets |
| Manchester | Bit-pair generation compressed into a counted loop |
| LED | One 24-bit WS2812-style pulse train and low reset interval |
| JTAG | TMS/TDI sequences with TDO capture, including reset and idle |

The device runs one program at a time. It keeps the last eight samples and has no streaming FIFO. RX firmware assumes an idle line before the start bit. The I²C examples assume one controller. Electrical compatibility, clock-domain margins and device interoperability require board tests.

## Waveforms from RTL simulation

![Five Verilator traces showing UART, SPI, I²C clock stretching, a compressed loop and watchdog release](docs/traces.svg)

In the third panel PinSeq releases SCL at cycle 272. The simulated peripheral holds it low for 16 more clocks, then acknowledges the address with SDA low. The final panel shows a different outcome when a wait never completes. At cycle 1,048,576 the watchdog sets fault and releases P0. See [capture conditions](docs/verification.md#trace-captures).

## Results

| Experiment | Outcome |
|---|---|
| Repeated event blocks, 2,000 seeded inputs | 45,436 → 15,529 words across the corpus, 65.8% fewer, identical levels and sample positions |
| UART TX reference comparison | 1,792 byte/rate pairs passed |
| RTL stress | 1,000 transactions plus overflow, partial load and exact watchdog boundary |
| Symbolic checks | No counterexample within 24 cycles under the fetch abstraction |
| Yosys generic synthesis | 4,004 primitive cells, including 1,600 enabled memory flops, before technology mapping |

![UART payload matches versus baud mismatch](docs/drift.svg)

The timing sweep uses five byte values and four start phases per offset. The plotted successes count matching payloads. This cannot establish a guaranteed tolerance. See the [raw measurements](docs/drift.csv) and [engineering log](LOG.md) for the measurement method and unsuccessful trials.

### Compiler performance and ML-guided tests

Indexing equal events reduced median compile time for 500 mixed synthetic programs from 319 ms to 21 ms locally. All 6,580 comparisons against v1.0.0 returned identical words or rejection messages.

The [size model](ml/size_model.py) selected **798 near-full images in 1,000 picks** across ten seeds. A rule based on distinct transitions found 664 and the earlier 15-NN model found 600. A hit means 61–64 words after compression. [Benchmark methods and results](benchmarks/README.md)

```sh
python3 ml/boundary.py          # Compare all five selectors
python3 ml/boundary.py --exact  # Target exactly 64 words
python3 ml/boundary.py --rtl    # Replay loadable model picks against the RTL
```

## Reproduce the checks

On Linux with Icarus Verilog, make, Python 3.11 or 3.12 and a virtual environment, run from the repository root.

```sh
python3 -m pip install -r test/requirements.txt
sh regress.sh
(cd test && make && python3 -m cocotb_tools.check_results results.xml)
python3 -m pip install yowasp-yosys==0.72.0.0.post1310
python3 formal.py
yowasp-yosys -p 'read_verilog src/project.v; synth -noabc; check; stat'
```

The original directed suite also runs with a C++20 compiler, make, `pip install verilator==5.54.0` and `sh run.sh`. The [GDS workflow](.github/workflows/gds.yaml) uses Tiny Tapeout's ttihp27a action for physical design, precheck and gate simulation. It runs on changes to the hardware or physical configuration and can be dispatched manually. The [verification notes](docs/verification.md) distinguish which tests run at each layer.

## License and authorship

Apache-2.0. This project was developed with substantial assistance from OpenAI ChatGPT/Codex. The assistant proposed the architecture, wrote and revised RTL, compilers, driver, verification code, workflows and documentation, ran tools and interpreted failures. The design uses Tiny Tapeout's configuration, workflow and testbench scaffolding. No fabricated-silicon measurements are claimed.
