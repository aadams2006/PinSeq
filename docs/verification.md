# What the checks establish

## Software and waveform equivalence

[verify.py](../verify.py) expands emitted words one clock at a time and compares pin values, drive masks and sample strobes to literal programs. The interval optimizer searches non-nested tandem repeats. It does not optimize arbitrary control flow. A seeded generator deliberately favors repeated workloads. The word savings in the README should not be extrapolated to random payloads. Absolute timing checks use integer arithmetic, so a floating-point tolerance cannot hide an extra clock.

## RTL

| Check | Expected observable | Limitation |
|---|---|---|
| [Directed bench](../tb.sv) | Literal UART frame, SPI reply, stretch extension, ACK/NACK, reset | Uses internal busy and separate baseline firmware |
| [Stress](../stress.sv) | Reference pin states every clock, RX per event, timeout boundary | Constant P2 during each event |
| [Drift](../drift.sv) | RX byte after a separately timed serial frame | No electrical noise, no metastability model |
| [Peer tests](../test/test.py) | Pin-level SPI edges, I²C START/clock/data behavior, UART capture, LED and TAP timing | Ideal digital peers, no physical pad delays |
| [Bounded properties](../formal.py) | Controller safety for arbitrary sampled host inputs from reset | Fetched word unconstrained, 24 clocks only |

[Regression evidence](https://github.com/aadams2006/PinSeq/actions/runs/51389795320) includes the concrete tests and symbolic job. Failure history and corrections are preserved in [LOG.md](../LOG.md). The formal harness changes only a temporary source copy. It checks recovery and address invariants and does not prove that a given program implements a bus specification.

## Physical implementation

The [baseline](https://github.com/aadams2006/PinSeq/actions/runs/51385741255) is the earlier 32-word design. Use the [64-word run](https://github.com/aadams2006/PinSeq/actions/runs/51386103730) for the submitted hardware. The latter was triggered by [57563e4](https://github.com/aadams2006/PinSeq/commit/57563e4c47e06546259c569cd8d7651c5ff80d0f). Later changes to firmware and test files do not change that layout. The gate test in that revision checks a two-word pulse, sample and clear. The expanded peer checks were added later and run on RTL. A fresh manual GDS run at main uses the expanded testbench.

These checks are separate from the [datasheet build](https://github.com/aadams2006/PinSeq/actions/runs/51389795175). Review the GDS, precheck and gate jobs individually. A green Python or RTL check does not establish physical readiness.

## Board bring-up

1. Start with no peripherals connected. Reset and check the raw two-word test in the [datasheet](info.md) with P2 pulled high. Verify P0 high for eight periods, about 667 ns at 12 MHz.
2. Loop P0 to P2 with no external drivers. Run SPI mode 0. Expect the transmitted byte in RX. Repeat with the other modes and inspect clock polarity.
3. Connect pull-ups and a known I²C peripheral with suitable levels. Probe a known and an absent address. Check that the lines are released after STOP.
4. Capture P4 and P5 alongside the bus during error testing. Clear and reload after a fault. Confirm the actual signal levels, edge rates and period on the board before increasing speed.
