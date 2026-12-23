"""Print loadable words in hexadecimal, or list available examples."""
import sys
from pinseq import tx, receive, spi, i2c, jtag, manchester, pixels

images = {
    "tx": tx(0x53), "rx": receive(),
    "write": i2c(0x50,0x96), "read": i2c(0x50,read=True,fast=True),
    "led": pixels(0x113355), "manchester": manchester(0xff),
    "tap": jtag([1]*5+[0],[0]*6),
    **{f"spi{i}": spi(0x96,i) for i in range(4)}
}

if __name__ == "__main__":
    if len(sys.argv) == 1:
        for name, words in images.items():
            print(name, len(words))
    else:
        for word in images[sys.argv[1]]:
            print(f"{word:07x}")
