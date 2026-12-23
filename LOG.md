# Engineering log

## E01 · Establish a baseline

32 × 20 flip-flop store, 12 MHz, registered drive levels, four programmable pins. Replayed a UART frame, SPI exchange and I2C probe in Verilator. Holding SCL low past a scheduled edge exposed a short high phase. Counting consecutive synchronized high samples fixed that test. The 32-word probe exhausted memory. A data transfer needs more storage or compression.

## E02 · Start the physical flow

Imported config, metadata, test harness, license and actions from TinyTapeout/ttihp-verilog-template main. Selected the competition 8x4 slot and 83.33 ns period. Kept the ttihp27a action and CMOS5L. Omitted the optional Pages viewer to avoid an unrelated deployment. GDS runs on physical input changes or manual dispatch. A short external pulse test checks sample and reset without hierarchical references.

## E03 · Choose instruction depth and fetch path

Compared two revisions using YoWASP Yosys 0.72 with the command below.

    yowasp-yosys -p 'read_verilog src/project.v; synth -noabc; check; stat'

| Design | generic cells | memory DFFE | mux | check problems |
|---|---:|---:|---:|---:|
| 32 × 20 baseline | 1848 | 640 | 941 | 0 |
| 64 × 25 with control flow | 4004 | 1600 | 1783 | 0 |

Generic primitives are not mapped cell areas. The second design fits an unrolled address and one data byte. A single read port feeds an instruction register, avoiding separate mux trees for the active word and the next outputs. Five 5-bit writes load one word. A single counter handles non-nested loops. A 20-bit watchdog limits any run to about 87 ms to bound stuck waits and branch cycles. P4–P7 report busy, fault, synchronized write echo and full. Host commands pass through two stages. The data bus must remain stable across the strobe.

Verilator replayed the four original checks with updated load widths and status masking. Initial GDS workflow started on GitHub. Physical results must be checked separately for each RTL revision.

## E04 · Compile transitions instead of adding peripherals

UART uses rounded absolute deadlines to limit cumulative phase drift. The earlier 104-cycle constant interval at 115200 baud loses 1/6 clock per bit. A separate RX image arms on low P2 and samples eight bit centers. SPI changes polarity and phase in software. I2C now covers a one-byte write or read and branches to STOP when the address is refused. The low interval reserves three cycles for data hold. SCL release allows two synchronizer clocks. Other examples exercise TMS/TDI vectors, Manchester coding and LED pulses without RTL edits.

The compressor minimizes word count over literal events and flat repeated blocks. For each suffix compare one literal plus the optimal remaining cost against every legal size-m block repeated k times at cost m+1 plus the optimal suffix. Charge the loop instruction's one cycle to the final interval. Disallow conditional, sampled or one-clock tails. This avoids moving the sample instant. Exact matching intentionally leaves opportunities such as variable payload compression unused.

## E05 · Verify timing and compression

Added a standalone trace interpreter that models loop cycle cost and sample positions. Seed 20261223 generates 2,000 repeated workloads, each followed by a compressible suffix to exercise relocated targets and loop counter reuse. These are repeat-heavy inputs, not a prediction of average memory savings. Check 256 UART bytes at seven baud rates against the half-clock phase bound. Also run the original directed SystemVerilog bench in Icarus alongside the cocotb signal test. GitHub's original RTL smoke test passed for both hardware revisions. The local executor disconnected during cocotb setup. Subsequent tests run in GitHub Actions.

## E06 · Move checking to the pins

[Compiler run](https://github.com/aadams2006/PinSeq/actions/runs/51386913176) passed. The generated workloads used 45,436 literal words and 15,529 packed words. The repeated Manchester byte used three words instead of sixteen. All 1,792 UART frames matched. This result covers the compiler and its interpreter, so the next check uses actual RTL. The new cocotb bench drives the host strobes and peer pins directly. It checks the SPI capture edge for each mode, an LSB-first UART sender, I2C byte read/write and the early STOP path, a real hardware loop, full memory, bad branch and empty start.

### E06 failure and correction

[First peer test](https://github.com/aadams2006/PinSeq/actions/runs/51387217902) observed RX=44 after an acknowledged write of 0x96. That is the low byte of 0x96 shifted left with the ACK. The compiler had passed the sample flag as output data and the SCL wait flag as sample. Every bit was captured and the high time ignored clock stretching. Changed to keyword arguments. Added checks for exactly 2 write samples, 9 read samples, 19 guarded high phases including STOP and zero drive values. The original probe uses a separate baseline generator, explaining why its test passed.

[Corrected peer run](https://github.com/aadams2006/PinSeq/actions/runs/51387455349) passed both the pulse and protocol tests.

## E07 · Separate hardware stress from compiler checks

Generate 1,000 transactions directly from xorshift32 seed 0x1234abcd in stress.sv. Compare every pin interval against its input event, including changing direction masks and RX shift history. Leave P2 as input with a constant peer value per interval. Require at least three cycles per interval so the sample sees the new level. Separately run an intentional self-loop for the full watchdog duration. Check the final busy cycle, released pins on timeout, a 65th word and a partial start. Use Icarus in CI to keep the long watchdog test independent of Python callback overhead.

[Stress run](https://github.com/aadams2006/PinSeq/actions/runs/51387716267) passed all 1,000 cases, timeout, overflow and partial-word checks.

## E08 · Symbolic controller check

Use Yosys SAT over 24 clocks from reset with arbitrary pins. Replace both instruction fetch reads in a temporary copy with an unconstrained 25-bit word. This overapproximates instruction values and removes the RAM from the controller proof. The harness checks state bounds, PC validity, stalled intervals, reset, fault isolation and count stability. A 24-step bound can reach execution but cannot reach full memory or watchdog expiry. The long concrete tests exercise those cases. This does not prove memory coherence, protocol timing or analog synchronizer behavior.

The [first symbolic run](https://github.com/aadams2006/PinSeq/actions/runs/51388088888) stopped before SAT. Yosys 0.72 rejected lowering edge-triggered check cells directly. Added async2sync before chformal and dffunmap for SAT. This normalization only affects the verification copy.

## E09 · Remove ambiguous read status

Inspection showed a rejected read address and a successful read of byte 0x01 both returned RX=1. A write has a spare status bit but a read uses all eight. The read program now branches around a STOP-and-fault path on ACK. A rejected address releases the bus before deliberately targeting unloaded slot 63. This uses the controller's existing fault mechanism and requires the standalone 56-word image. Do not append words to that image. The read phase can merge low periods because SDA stays released. That saves nine words, giving room for the five-word error path. The verifier counts both static STOP guards, while the peer observes only one per execution.

[Bounded SAT](https://github.com/aadams2006/PinSeq/actions/runs/51388323800) passed after normalizing clocked checks. [Read rejection regression](https://github.com/aadams2006/PinSeq/actions/runs/51388554617) passed with a peer refusing the read address.

## E10 · Host and remaining waveforms

Added host.py with bus callbacks so the driver makes no assumptions about a board's pin numbering. A two-microsecond guard is 24 clocks at the intended rate. Check echo on both phases, handle programs shorter than a host poll, and bound host polling separately from the hardware watchdog. A mock reconstructs transmitted words and tests a short completion. No physical host has been connected. Added black-box timing checks for the six-clock TAP reset/idle sequence and a 24-bit LED stream including the full low reset period.

[Host and waveform regression](https://github.com/aadams2006/PinSeq/actions/runs/51388854580) passed. The programming reference now records synchronization assumptions, command priority and the input timing required of an external peer. The datasheet pulse is expressed as two raw words so it can be reproduced without the compiler.

## E11 · UART clock mismatch

Sweep the external transmitter from −8% to +8% baud offset in 1% steps, four start phases and five bytes (00, FF, 55, AA, 53 hex). Replay the same compiled RX program for all 340 cases. Drive transitions independently of the receiver clock. Simulation uses a scaled 10,000 ps clock and rounds each remote bit period once. Require every test within ±4% to pass before seeing results. The final data center is 8.5 bit periods from the start. A 4% mismatch consumes about 0.34 bit of a half-bit margin. Test the wider range to reveal failure rather than hiding it. Payload matches alone do not imply stop or framing checks.

[UART sweep](https://github.com/aadams2006/PinSeq/actions/runs/51389371950) met the ±4% criterion. Every tested byte matched at the sampled offsets from −5% through +5%. At −6% eight matched. At +6% eleven matched. This is a deterministic grid, not a guaranteed tolerance or bit error rate. Some repeated bits mask a shifted sample. The CSV and chart use actual simulator output.

![UART sweep](docs/drift.svg)

The standard Tiny Tapeout documentation job now builds the datasheet on metadata changes. The shell regression script shares the exact same commands with CI.

## E12 · Reproducibility review

The [shared regression script](https://github.com/aadams2006/PinSeq/actions/runs/51389795320) and [Tiny Tapeout datasheet](https://github.com/aadams2006/PinSeq/actions/runs/51389795175) passed. Added links between each result and its test layer, explicitly separating the initial gate smoke test from later RTL peer coverage. The host binding is portable and has only been exercised with a mock. Board instructions are a proposed procedure.

## E13 · Compare physical implementations

Both jobs used the IHP CMOS5L 8×4 allocation and a clock constraint of 83.33 ns. Numbers below come from the two build logs. The generic Yosys counts above were computed separately.

| Metric | [32-word job](https://github.com/aadams2006/PinSeq/actions/runs/51385741255/job/158766937825) | [64-word job](https://github.com/aadams2006/PinSeq/actions/runs/51386103730/job/158768216520) |
|---|---:|---:|
| Last Yosys chip area report, µm² | 70,190.97 | 166,430.41 |
| Global placement cell area, µm² | 76,542.74 | 189,760.45 |
| Last detailed placement utilization | 7.3% | 17.2% |
| Last total wire length report, µm | 198,926 | 674,284 |
| Estimated clock, slow corner, MHz | 120.94 | 93.25 |
| Estimated clock, typical corner, MHz | 188.37 | 146.20 |
| Estimated clock, fast corner, MHz | 278.91 | 220.40 |
| Routing DRC, Magic DRC and LVS | Clear | Clear |
| Setup, hold, max slew, max cap violations | None reported | None reported |

More storage and a wider ISA increased routing demand. The new implementation used about 2.48 times the placed cell area and 3.39 times the wire length. The two revisions differ in several ways, so this is not an isolated measure of RAM cost. The floorplan still has headroom. The design retains flip-flops to avoid macro power integration and keep one-cycle control transfers. Clock figures come from the post-route Possible Clock Frequencies table. They do not include an external board timing guarantee. Firmware is calibrated for 12 MHz.

The [64-word gate simulation](https://github.com/aadams2006/PinSeq/actions/runs/51386103730/job/158812318250) passed test.pulse, one test over 11,875.09 ns of simulated time. Only the initial pulse, RX and clear sequence ran on the netlist. See the [physical run](https://github.com/aadams2006/PinSeq/actions/runs/51386103730) for the submission archive, render, logs and gate-level results. GitHub retains workflow artifacts for a limited period.

## E14 · Precheck and release evidence

Both the [baseline precheck](https://github.com/aadams2006/PinSeq/actions/runs/51385741255/job/158805624982) and the [64-word precheck](https://github.com/aadams2006/PinSeq/actions/runs/51386103730/job/158812318328) passed. The 64-word KLayout main table ran for 2,978.91 seconds. The final log explicitly reports a pass for tt_um_aadams_pinseq.gds. All three jobs in [the physical workflow](https://github.com/aadams2006/PinSeq/actions/runs/51386103730) completed successfully.

The 64-word run is the source of the archive linked in the README. The RTL, source list, configuration and physical workflow are unchanged since that run. Physical checks do not establish silicon functionality. No fabrication order or contest submission was made.
