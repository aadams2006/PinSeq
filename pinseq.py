"""Timing compiler. A program is a list of 25-bit integers."""
from assemble import assemble

CLK = 12_000_000


def event(n, oe=0, data=0, sample=False, scl=False, level=None):
    word = next(assemble([(n, oe, data, sample, scl)]))
    if level not in (None, 0, 1):
        raise ValueError("P2 condition must be 0 or 1")
    return word if level is None else word | (1 << (20 + level))


def branch(target, bit, drive=0):
    if not 0 <= target < 64 or bit not in (0, 1) or not 0 <= drive < 256:
        raise ValueError("Bad branch operand")
    return (1 << 22) | bit << 21 | target << 10 | drive


def fit(words):
    if not 1 <= len(words) <= 64 or any(not 0 <= w < 2**25 for w in words):
        raise ValueError(f"Invalid image ({len(words)} words)")
    return words


def compress(words):
    """Minimum words over flat, exact tandem repeats with an unconditional tail."""
    if any(w < 0 or w >= 1 << 22 for w in words):
        raise ValueError("Expected straight-line events")
    n = len(words)
    cost = [0] * (n + 1)
    # A repeated block must start with the same word. Link occurrences
    # backwards so candidates still visit shortest periods first on ties.
    next_equal = [n] * n
    first = {}
    choice = {}
    for i in reversed(range(n)):
        cost[i] = 1 + cost[i+1]
        choice[i] = (1, 1)
        j = next_equal[i] = first.get(words[i], n)
        first[words[i]] = i
        limit = (n + i) // 2
        while j <= limit:
            size = j - i
            j = next_equal[j]
            if size + 1 >= cost[i]:
                break
            tail = words[i+size-1]
            if tail & 0x300300 or tail >> 10 == 0:
                continue
            for k in range(2, min(256, (n-i)//size)+1):
                end = i + k*size
                if words[end-size:end] != words[i:i+size]:
                    break
                candidate = size + 1 + cost[end]
                if candidate < cost[i]:
                    choice[i] = (size, k)
                    cost[i] = candidate
    out = []
    i = 0
    while i < n:
        size, k = choice[i]
        addr = len(out)
        out.extend(words[i:i+size])
        if k > 1:
            out[-1] -= 1024  # charge LOOP to the last interval
            out.append(1 << 24 | (k-1) << 16 | addr << 10 | (out[-1] & 255))
        i += size*k
    return fit(out)


def ticks(rate, count):
    """Round absolute deadlines, then difference to bound phase drift."""
    if not 0 < rate <= CLK:
        raise ValueError("Unrepresentable rate")
    t = [(2*i*CLK + rate)//(2*rate) for i in range(count+1)]
    return [b-a for a,b in zip(t, t[1:])]


def bits(byte, msb=True):
    if not 0 <= byte <= 255:
        raise ValueError("Byte out of range")
    return [(byte >> i) & 1 for i in (reversed(range(8)) if msb else range(8))]


def hold(n, oe=0, value=0, sample=False):
    out = []
    while n > 1024:
        out.append(event(1024, oe, value))
        n -= 1024
    return out + [event(n, oe, value, sample)]


def tx(byte, baud=115200, parity=None):
    if not 9600 <= baud <= 1_000_000:
        raise ValueError("Unsupported TX rate")
    payload = bits(byte, False)
    if parity not in (None, "even", "odd"):
        raise ValueError("Invalid parity")
    if parity:
        payload.append((sum(payload) & 1) ^ (parity == "odd"))
    frame = [1, 0] + payload + [1]
    return compress([w for d,b in zip(ticks(baud,len(frame)), frame) for w in hold(d,1,b)])


def receive(baud=115200):
    # Synchronizer delay affects both start detection and subsequent samples.
    if not 9600 <= baud <= 1_000_000:
        raise ValueError("Unsupported RX rate")
    out = [event(1, level=0)]
    prev = 1
    for i in range(8):
        mid = ((3+2*i)*CLK + baud)//(2*baud)
        out.extend(hold(mid-prev, sample=True))
        prev = mid
    return compress(out)


def spi(byte, mode=0, hz=1_000_000):
    if mode not in range(4) or not 6000 <= hz <= 1_000_000:
        raise ValueError("Invalid SPI mode or frequency")
    idle, phase = divmod(mode, 2)
    a, b = idle*2, (1-idle)*2
    half = round(CLK/(2*hz))
    out = [event(half,11,a|8)]
    last = 0
    if phase:
        out.append(event(half,11,a))
    for bit in bits(byte):
        out.extend([event(half,11,(b if phase else a)|bit),
                    event(half,11,(a if phase else b)|bit,True)])
        last = bit
    if not phase:
        out.append(event(half,11,a|last))
    return compress(out + [event(half,11,a|8)])


def i2c(address, data=None, read=False, fast=False):
    """Single-byte controller. NACK on address skips directly to STOP."""
    if not 0 <= address < 128 or (read and data is not None):
        raise ValueError("Invalid address or direction")
    lo, high = (16,12) if fast else (60,58)
    out = [event(lo,4)]
    old = 4

    def pulse(bit, sample=False):
        nonlocal old
        mask = 0 if bit else 4
        out.extend([event(3, old|2), event(lo-3,mask|2),
                    event(high,mask,sample=sample,scl=True)])
        old = mask

    for bit in bits(2*address+int(read)):
        pulse(bit)
    pulse(1,True)
    if read or data is not None:
        guard = len(out)
        out.append(0)
        if read:
            # Distinguish a refused address from a legitimate byte 0x01.
            # Address ACK skips the error epilogue. NACK issues STOP then
            # deliberately takes the out-of-image trap (this image is <64).
            out[guard] = branch(guard+6,0)
            out.extend([event(3,2),event(lo-3,6),event(high,4,scl=True),
                        event(lo),branch(63,1)])
            # SDA stays released from address ACK through the final NACK.
            for i in range(9):
                out.extend([event(lo,2),event(high,sample=i<8,scl=True)])
            assert len(out)+4 < 64
        else:
            for bit in bits(data):
                pulse(bit)
            pulse(1,True)
            out[guard] = branch(len(out),1)
    return fit(out + [event(3,2),event(lo-3,6),event(high,4,scl=True),event(lo)])


def manchester(byte):
    return compress([event(6,1,b) for bit in bits(byte) for b in (bit,1-bit)])


def pixels(rgb):
    if not 0 <= rgb < 1 << 24:
        raise ValueError("Expected 24 bits in wire order")
    out = []
    for b in f"{rgb:024b}":
        hi = 9 if b == "1" else 4
        out.extend([event(hi,1,1),event(15-hi,1)])
    return compress(out + hold(4200,1))


def jtag(tms, tdi):
    if len(tms) != len(tdi) or not tms:
        raise ValueError("Need matching nonempty TMS/TDI vectors")
    out = []
    for m,d in zip(tms,tdi):
        if m not in (0,1) or d not in (0,1):
            raise ValueError("Expected bits")
        v = m*8 + d
        out.extend([event(6,11,v),event(6,11,v|2,True)])
    return compress(out + [event(6,11,v)])
