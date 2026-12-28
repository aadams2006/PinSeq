# What the checks establish

## Software and waveform equivalence

[verify.py](../verify.py) expands emitted words one clock at a time and compares pin values, drive masks and sample strobes to literal programs. The interval optimizer searches non-nested tandem repeats. It does not optimize arbitrary control flow. A seeded generator deliberately favors repeated workloads. The word savings in the README should not be extrapolated to random payloads. Absolute timing checks use integer arithmetic, so a floating-point tolerance cannot hide an extra clock.

## Compiler test selection

Can we target the last four slots of the 64-word store before running compression? For each seed, [boundary.py](../ml/boundary.py) trains on 600 compiler outcomes and ranks a separate pool of 1,200 programs. Each program has a random prefix and repeated blocks. A hit is an accepted 61–64 word image. Overflow counts as a miss. For every accepted image tested, the checker compares the original and compressed output, drive enables and sample flags clock by clock.

### Original nearest-neighbor experiment

The 15-NN features are the number of distinct events, distinct adjacent event pairs and raw length divided by ten. The score is the fraction of hits among the 15 nearest training examples by Euclidean distance. The comparison rule ranks by how close the distinct-event count is to 62.5. Each method picks 100 programs from the same shuffled pool before compilation. Picks can overlap across methods.

| Seed | Random hits | Distinct-event hits | 15-NN hits |
| --- | ---: | ---: | ---: |
| 20261224 | 5 | 16 | 61 |
| 42 | 6 | 21 | 54 |
| 7 | 11 | 20 | 65 |
| Total per 300 picks | 22 (7.3%) | 57 (19.0%) | 180 (60.0%) |

```sh
for seed in 20261224 42 7; do
  python3 ml/boundary.py --seed "$seed" --budget 100
done
```

The 8.2× ratio is 180/22. Training costs 600 extra compilations per seed. The selector targets this synthetic distribution and excludes external waits and conditional branches. The experiment does not establish faster verification, increased RTL coverage, more bugs found or optimal rejection of oversized images.

### Learned size error and RTL replay

The [size model](../ml/size_model.py) estimates the image length as one plus the number of distinct adjacent event pairs. A repeated block can add a single back edge. Where the distance to the previous matching event changes, the model counts possible repeat starts whose preceding word cannot donate a clock to LOOP. It groups programs by this count (0, 1, 2, or 3+). This is a heuristic feature, not a legality check.

For each group it learns a histogram of actual compiler length minus estimated length, including overflows. An unseen group uses the pooled histogram. The score is the fraction of observed errors that would put a candidate in the requested range. The compiler still decides which images fit. [Ten-seed results](../benchmarks/README.md)

Run `python3 ml/boundary.py --rtl` with Icarus and vvp or pip-installed Verilator. The [replay driver](../ml/replay.py) passes only loadable picks to the [external bench](../test/benches/boundary.sv). It uses the literal source events to predict every clock, assuming ideal pull-ups and P2 feedback through two synchronizer stages. The bench checks FULL, busy, fault, output values, direction masks, RX history and completion. It never reads internal RAM. The default seed selected 100 programs, including 12 overflows. All 88 loadable images passed Verilator, including 11 exactly full images.

## Trace captures

[Five waveforms](traces.svg) show Verilator 5.054 samples after rising edges of the 64-word RTL. Cycle zero is the first busy cycle after RUN. Each panel has its own time scale. A test harness loaded five chunks per instruction through the host interface. The nominal clock is 12 MHz.

| Panel | Stimulus and observation |
| --- | --- |
| UART | `tx(0x53)` sends the least significant bit first. The complete frame with leading idle takes 1,146 clocks. |
| SPI | `spi(0x96, 0)` presents eight bits on P0 at rising P1 edges with P3 low. |
| I²C | `i2c(0x50, fast=True)` probes the address. The peer holds SCL low during cycles 272–287 and pulls SDA low for ACK. Bus traces combine ideal pull-ups, peer drives and RTL enables. |
| LOOP | The README square wave compiles to four words. Eight 12-clock periods precede one low idle clock. |
| Watchdog | `event(1, oe=1, data=1, level=0)` waits for P2 low while the harness holds P2 high. The final window shows busy falling, fault rising and P0 becoming high impedance. |

## RTL

| Check | Expected observable | Limitation |
|---|---|---|
| [Directed bench](../test/benches/tb.sv) | Literal UART frame, SPI reply, stretch extension, ACK/NACK, reset | Uses internal busy and separate baseline firmware |
| [Stress](../test/benches/stress.sv) | Reference pin states every clock, RX per event, timeout boundary | Constant P2 during each event |
| [Drift](../test/benches/drift.sv) | RX byte after a separately timed serial frame | No electrical noise, no metastability model |
| [Peer tests](../test/test.py) | Pin-level SPI edges, I²C START/clock/data behavior, UART capture, LED and TAP timing | Ideal digital peers, no physical pad delays |
| [Bounded properties](../formal.py) | Controller safety for arbitrary sampled host inputs from reset | Fetched word unconstrained, 24 clocks only |

[Regression evidence](https://github.com/aadams2006/PinSeq/actions/runs/52147068539) includes the concrete tests and symbolic job. Failure history and corrections are preserved in [LOG.md](../LOG.md). The formal harness changes only a temporary source copy. It checks recovery and address invariants and does not prove that a given program implements a bus specification.

## Physical implementation

The [v1.0.0 build](https://github.com/aadams2006/PinSeq/actions/runs/52147120443) passed GDS, precheck and both gate tests (pulse and protocols). The [release](https://github.com/aadams2006/PinSeq/releases/tag/v1.0.0) preserves the archives. The ML replay bench runs separately on RTL. The [engineering log](../LOG.md) compares the earlier 32-word and 64-word layouts.

These checks are separate from the [datasheet build](https://github.com/aadams2006/PinSeq/actions/runs/52147068572). Review the GDS, precheck and gate jobs individually. A green Python or RTL check does not establish physical readiness.

## Board bring-up

1. Start with no peripherals connected. Reset and check the raw two-word test in the [datasheet](info.md) with P2 pulled high. Verify P0 high for eight periods, about 667 ns at 12 MHz.
2. Loop P0 to P2 with no external drivers. Run SPI mode 0. Expect the transmitted byte in RX. Repeat with the other modes and inspect clock polarity.
3. Connect pull-ups and a known I²C peripheral with suitable levels. Probe a known and an absent address. Check that the lines are released after STOP.
4. Capture P4 and P5 alongside the bus during error testing. Clear and reload after a fault. Confirm the actual signal levels, edge rates and period on the board before increasing speed.
