"""Portable host for a 12 MHz PinSeq. Bind the callbacks to your GPIO library."""


class PinSeq:
    def __init__(self, write_ui, read_uio, read_uo, sleep_us):
        self.write = write_ui
        self.status = read_uio
        self.result = read_uo
        self.delay = sleep_us

    def put(self, value):
        self.write(value)
        self.delay(2)  # 24 clocks at 12 MHz

    def clear(self):
        self.put(128)
        self.put(0)

    def load(self, words):
        if not 1 <= len(words) <= 64 or any(not 0 <= w < 1 << 25 for w in words):
            raise ValueError("Bad program image")
        self.clear()
        for index, word in enumerate(words):
            for shift in range(0,25,5):
                data = word >> shift & 31
                self.put(data)
                self.put(data | 32)
                high = self.status()
                self.put(data)
                low = self.status()
                if high & 96 != 64 or low & 96:
                    self.clear()
                    raise RuntimeError("Load failed at word %d" % index)
        self.put(0)
        if bool(self.status() & 128) != (len(words) == 64):
            self.clear()
            raise RuntimeError("Unexpected full flag")

    def run(self):
        if self.status() & 48:
            raise RuntimeError("Core busy or faulted")
        self.put(64)
        self.put(0)
        # Short programs can finish before the first poll.
        for _ in range(10001):
            flags = self.status()
            if flags & 32:
                raise RuntimeError("Core fault, clear and reload")
            if not flags & 16:
                return self.result() & 255
            self.delay(10)
        self.clear()
        raise RuntimeError("Host timeout")


def from_hex(path):
    with open(path) as f:
        return [int(line,16) for line in f if line.strip()]
