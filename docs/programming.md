# PinSeq programming manual

## Execution

The core runs on one clock, nominally 12 MHz. An interval of n clocks lasts n/12 microseconds. A two-flop synchronizer samples P1 and P2 continuously. A change applied just after a rising edge reaches the execution logic on the third following edge. Account for uncertainty near setup and hold boundaries.

Sixty-four 25-bit words share one combinational read port. A registered current instruction drives P0–P3. At an interval boundary the core captures the next instruction and updates the program counter on the same edge. There is no fetch bubble. A control word is itself a one-clock interval. Set its low byte explicitly to avoid a spurious pin transition.

The host can append words while idle or replay the loaded image. The instruction store is uninitialized after power-up. Synchronous reset clears the valid count and output register. An out-of-range taken branch faults before any invalid instruction can reach the pins. Sequential fall-through at the end succeeds, retaining the last drive levels. A new run clears RX, the loop counter and watchdog. Clear releases the pins and discards the image.

## Word format

Bit 24 selects LOOP. Otherwise bit 22 selects BRANCH. All other words are EVENT. Bit 23 is reserved outside LOOP and should be zero.

| Bits | EVENT | BRANCH | LOOP |
|---|---|---|---|
| 24 | 0 | 0 | 1 |
| 23–16 | See below | 22 set, 21 expected RX bit, rest zero | Additional iterations, 0–255 |
| 15–10 | Low duration bits | Word address | Word address |
| 9 | Require P1 high | 0 | 0 |
| 8 | Shift P2 into RX on completion | 0 | 0 |
| 7–4 | Drive enable mask | Drive enable mask | Drive enable mask |
| 3–0 | Drive value | Drive value | Drive value |

EVENT bits 19–10 encode clocks minus one, from 1 through 1024 clocks. Bit 20 requires P2 low. Bit 21 requires P2 high. A false condition resets elapsed time, so all required levels must hold for the entire interval. Setting both P2 guards stalls until timeout. RX shifts left on a sample. Only the last eight samples survive. The earliest of eight is in bit 7.

BRANCH compares RX bit 0 with bit 21. An equal value jumps, otherwise execution advances. A branch does not sample a pin. Use a preceding sample event. LOOP jumps while its shared iteration register is below the additional count, incrementing on each jump and clearing on fall-through. Use one loop at a time and leave through its fall-through path. Nested loops or jumping out early will share stale iteration state.

A busy run faults on its 1,048,576th execution clock, about 87.38 ms. The watchdog has priority over normal completion. Empty or partial start, simultaneous write and start edges, writing beyond capacity and an invalid taken destination also fault. Fault holds until clear, deselection or reset. It releases P0–P3. P4–P7 remain status outputs while selected and out of reset/clear.

## Wiring and host timing

| Port | Role |
|---|---|
| ui[4:0] | Five data bits, least significant chunk first |
| ui[5] | Write on synchronized rising edge |
| ui[6] | Run on synchronized rising edge |
| ui[7] | Synchronized level clear |
| uo[7:0] | RX, most recent eight samples |
| uio[3:0] | P3–P0 programmable, with synchronized input paths on P1 and P2 |
| uio[4] | Busy |
| uio[5] | Sticky fault |
| uio[6] | Delayed write level, not a guarantee of acceptance |
| uio[7] | Full, 64 words loaded |

1. Supply the 12 MHz clock. Set the host bus to zero. Keep ena high and rst_n low for at least four clocks, then release reset. Let external pulls establish idle levels.
2. Hold clear high for at least four clocks and low for at least four. Keep other controls low.
3. For each word write bit groups 4–0, 9–5, 14–10, 19–15 and 24–20. Present each group at least two clocks before strobing. Hold data through write high and low for at least three clocks each. The bus is a bundled-data interface. Independent two-flop sampling cannot make arbitrary asynchronous multibit changes atomic.
4. While idle pulse run high and low for at least three clocks each. Wait for synchronization before polling. Very short programs can finish between polls. Ignore RX during execution. Writes and starts recognized while busy are ignored. Keep controls low until the engine finishes.
5. Read status and RX. Clear on error. Pulse run to replay or clear before loading a new program. Reload after deselection.

### Host example

On a workstation run `python examples.py write > write.hex`. Copy that file and host.py to the controller. Supply GPIO functions that write the eight UI pins, read the eight UIO and UO pins respectively, and delay in microseconds. Configure P4–P7 as inputs on the host. The host must never drive against the core.

```python
from host import PinSeq, from_hex

engine = PinSeq(write_ui, read_uio, read_uo, sleep_us)
engine.load(from_hex("write.hex"))
ack_history = engine.run()
print("both acknowledged" if ack_history == 0 else "request refused")
```

## Protocol contracts

| Generator | Wiring | Contract |
|---|---|---|
| tx | P0 TX | One initial idle bit, start, eight LSB-first bits, optional even/odd parity, one stop |
| receive | P2 RX | Arm while idle, wait for low, capture eight bit centers. Reverse RX bits for the host byte. No parity or stop validation |
| spi | P0 MOSI, P1 SCLK, P2 MISO, P3 active-low select | One MSB-first byte in mode 0–3. Default 1 MHz. Round half period to an integer. MISO must stay valid into the sample half-cycle |
| i2c | P1 SCL, P2 SDA with pull-ups | 7-bit address. Probe, one-byte write or one-byte read. Start only on idle bus. No arbitration or repeated START |
| manchester | P0 | One MSB-first byte. A one is high then low, six clocks per half |
| pixels | P0 | 24 bits in supplied wire order, 4 or 9 high clocks per 15, then 350 µs low. Confirm the specific LED's levels and timing |
| jtag | P0 TDI, P1 TCK, P2 TDO, P3 TMS | Paired TMS and TDI bits with TDO capture. Example applies five ones then zero to reset and leave the TAP in idle |

I2C nominal data phases use 60 low plus 58 guarded high cycles, or 16 plus 12 in fast mode. Ideal SCL loopback adds two synchronization clocks, giving 100 and 400 kHz. The address decision adds a control clock. Actual pulls, loads and clock stretching change the rate. The peer must release SDA after ACK. The read image ends in a controller NACK and STOP. A refused read signals fault after STOP via an intentional invalid jump. Treat the read image as standalone. A write returns zero only if both ACKs were low. RX=1 can mean either rejection.

The examples are timing demonstrations. They do not certify bus compliance. No USB or Ethernet PHY, external transceiver, SRAM macro, PLL or concurrent engines are assumed.
