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
