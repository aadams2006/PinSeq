## How it works

PinSeq stores timed pin states. The host loads a transaction and triggers playback at 12 MHz. Each interval can shift P2 into RX or wait for P1.

## How to test

Hold reset low for four rising edges and release it. Follow the host sequence in test/test.py with P2 high. P0 should pulse high for eight clocks and RX should return one.

## External hardware

Use pull-ups on P1 and P2 for open-drain I2C experiments. Keep the host and device on a common ground.
