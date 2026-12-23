## How it works

PinSeq plays 64 programmable 25-bit words at 12 MHz. Each word drives P0–P3 with an independent enable mask. Timed events last 1–1024 clocks and can wait for stable levels on P1 or P2 and sample P2 into RX. Control words branch on RX bit zero or repeat a sequence. A watchdog releases the programmable outputs on timeout.

## How to test

Set the input bus to zero, select the core and hold reset low for four clocks. Release reset and hold P2 high. Write 0x001d11 followed by 0x000010. Write five 5-bit chunks per word, least significant first. Present data on UI0–4 for two clocks and hold it through three clocks high and three low on UI5 for each chunk. Pulse UI6 high for three clocks. Expect an eight-clock pulse on P0, then low with RX equal to one. P4 reports busy, P5 fault, P6 the write echo and P7 full. Pulse UI7 for four clocks to abort and discard the program.

See docs/programming.md for full instruction fields, example wiring, host conventions and limitations. Run python examples.py to list firmware images.

## External hardware

Use an external host and shared ground. Leave P4–P7 undriven. Provide pull-ups on SCL and SDA for open-drain I2C. Choose appropriate logic level translation for attached devices and an idle pull-up on active-low SPI select. Reload the program after deselection.
