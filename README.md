# PinSeq | programmable pin timing experiments

An early RTL prototype for the [Jane Street challenge](https://blog.janestreet.com/protocol-emulator-asic-competition/). No physical flow has run. The 12 MHz clock is a design assumption. Testbench delays represent arbitrary simulation units. The checks count clock cycles.

## Run locally

Use Linux or WSL with Python 3, a C++ compiler and make. In this directory run

    python3 -m venv .venv
    . .venv/bin/activate
    python3 -m pip install verilator==5.54.0
    sh run.sh

If using a native Verilator 5 installation instead, replace python3 -m verilator with verilator in run.sh. Look for four PASS lines. The script regenerates three hex files and builds a SystemVerilog testbench. No FPGA is needed.

First experiment — change uart(0x53) in assemble.py to uart(0x55). Run again with the old expected frame. The test should fail. Sketch the ten bits from the start bit through the stop bit, LSB first. Update FRAME in tb.sv to match and rerun. The extra initial high bit establishes idle.

## Programming model

One word per output interval. assemble.py accepts tuples (cycles, enable_mask, output_value, sample, wait_high). For example (104,1,1,0,0) holds pin 0 high for 104 clocks and releases pins 1–3. Each word uses 20 bits.

| Bits | Meaning |
|---|---|
| 19–10 | Duration minus one, 1–1024 cycles |
| 9 | Reset interval counter whenever synchronized pin 1 reads low |
| 8 | At interval completion shift synchronized pin 2 into RX bit 0, shifting older bits left |
| 7–4 | Output enables for uio[3:0] |
| 3–0 | Registered output levels for uio[3:0] |

Inputs 1 and 2 pass through two flops. Allow for that latency in short events. A high wait may block forever. Outputs retain their final state until cleared or restarted. Only the most recent eight samples survive. Unwritten memory is never executed.

## Host interface

Use synchronous signals for now. Keep ena high. Assert rst_n low over a rising clock, then release. For each new program pulse ui_in[7] high to clear, then return to zero. With the write strobe low, place each successive five-bit piece of a word on ui_in[4:0], least significant piece first. Pulse ui_in[5] high and low for at least one clock each per piece. After four pieces the word is appended. Load 1–32 complete words. Pulse ui_in[6] high to run or replay. Read RX on uo_out after completion. Writes and starts during execution are ignored. Clear aborts. Keep controls low when idle. No external busy flag yet. See load() in tb.sv.

## Verification and limits

* UART transmits 0x53 in 8N1 at approximately 115385 baud on pin 0. The test compares every clock to a literal frame.
* SPI mode 0 transfers 0x96 and receives 0x3D at 1 MHz. Pins 0–3 are MOSI, SCLK, MISO and active-low select. The simulated peer drives MISO early. Sampling occurs at the end of the high interval using synchronized data. Test real setup and hold margins before claiming interoperability.
* I²C probes address 0x50 for writing. Pins 1 and 2 are SCL and SDA. Both require external pull-ups. Start only on an idle bus. The test models ideal pull-ups, a stretched clock, ACK and NACK. It checks drive masks and RX. With two extra synchronizer clocks per normal high phase the nominal bus rate is about 98.4 kHz. No payload, arbitration or timeout yet.
* Reset during transmission must release pins and clear RX. Tests use internal busy and are RTL-only.

## Route to submission

1. Start from main of https://github.com/TinyTapeout/ttihp-verilog-template . Keep its flow files. Replace src/project.v, set top_module to tt_um_aadams_pinseq, source_files to project.v, tiles to "8x4" and clock_hz to 12000000 in info.yaml. Fill in author, project and pin descriptions. Replace the template example tests. Check the actual timing constraints and run GDS early.
2. Add completion and timeout status, a safe asynchronous host handshake and a bounded repeat or shift instruction. The probe already consumes 32 words. Measure area before increasing storage.
3. Build an independent pin monitor. Sweep clock stretching and data arrival offsets. Save the smallest failing trace. Add a fourth protocol entirely in Python to demonstrate generality.
4. Verify timing after routing, Tiny Tapeout precheck and gate-level behavior. Document the assembler, results, limitations and AI use. Select an open-source license before publishing.

AI disclosure draft — ChatGPT generated the initial RTL, Python assembler, examples, testbench and notes, ran Verilator and revised the clock-stretch logic after testing. Update this with your own design decisions, independent checks and subsequent tool use.
