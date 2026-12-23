# Engineering log

## E01 · Establish a baseline

32 × 20 flip-flop store, 12 MHz, registered drive levels, four programmable pins. Replayed a UART frame, SPI exchange and I2C probe in Verilator. Holding SCL low past a scheduled edge exposed a short high phase. Counting consecutive synchronized high samples fixed that test. The 32-word probe exhausted memory. A data transfer needs more storage or compression.

## E02 · Start the physical flow

Imported config, metadata, test harness, license and actions from TinyTapeout/ttihp-verilog-template main. Selected the competition 8x4 slot and 83.33 ns period. Kept the ttihp27a action and CMOS5L. Omitted the optional Pages viewer to avoid an unrelated deployment. GDS runs on physical input changes or manual dispatch. A short external pulse test checks sample and reset without hierarchical references.
