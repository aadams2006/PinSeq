"""Deterministic tests of emitted pin traces and compression boundaries."""
import random
from examples import images
from pinseq import CLK, bits, compress, event, ticks, tx, fit


def expand(image):
    pc = counter = 0
    trace = []
    while pc < len(image):
        w = image[pc]
        pc += 1
        assert w >> 24 or not w & 0x300200  # no external waits in this model
        if w >> 24:
            trace.append((w & 255,False))
            if counter < (w >> 16 & 255):
                counter += 1
                pc = w >> 10 & 63
            else:
                counter = 0
        else:
            assert w < 1 << 20
            trace.extend([(w & 255,False)] * (w >> 10))
            trace.append((w & 255,bool(w & 256)))
        assert len(trace) < 100000
    return trace


def verify():
    from host import PinSeq
    writes = []
    host = PinSeq(writes.append,lambda: (writes[-1] & 32)*2 if writes else 0,
                  lambda: 0x96, lambda us: None)
    host.load(images["tx"])
    chunks = [d & 31 for d in writes if d & 32]
    recovered = [sum(c << (5*j) for j,c in enumerate(chunks[i:i+5]))
                 for i in range(0,len(chunks),5)]
    assert recovered == images["tx"]
    assert host.run() == 0x96
    rng = random.Random(20261223)
    before = after = 0
    for trial in range(2000):
        body = [event(rng.randint(1,12),rng.randrange(16),rng.randrange(16),
                      rng.randrange(4)==0) for _ in range(rng.randint(1,6))]
        raw = body*rng.randint(2,9) + [event(2,1,0)]*4
        packed = compress(raw)
        assert expand(raw) == expand(packed), trial
        before += len(raw)
        after += len(packed)
    print("seed 20261223, 2000 cases, words before/after", before, after)
    for rate in [9600,19200,38400,57600,115200,230400,1000000]:
        elapsed = 0
        for i,d in enumerate(ticks(rate,11),1):
            elapsed += d
            assert 2*abs(elapsed*rate-i*CLK) <= rate
        for byte in range(256):
            expected = []
            for bit,n in zip([1,0]+bits(byte,False)+[1], ticks(rate,11)):
                expected.extend([(16|bit,False)]*n)
            assert expand(tx(byte,rate)) == expected
    assert len(images["manchester"]) == 3
    assert len(images["write"]) == 60 and len(images["read"]) == 56
    for name,count in [("read",9),("write",2)]:
        assert sum(bool(w & 256) for w in images[name]) == count
        assert sum(bool(w & 512) for w in images[name]) == (20 if name == "read" else 19)
        assert all(w & 15 == 0 for w in images[name])
    assert len(fit([0]*64)) == 64
    for bad in [[],[0]*65,[-1],[1<<25]]:
        try:
            fit(bad)
        except ValueError:
            continue
        raise AssertionError("Accepted bad image")
    print("PASS compression equivalence, 1792 UART frames and image bounds")


if __name__ == "__main__":
    verify()
