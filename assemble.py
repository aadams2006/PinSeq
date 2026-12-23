"""Each event is (cycles, output enable, value, sample, wait_high)."""
def assemble(events):
    if not 1 <= len(events) <= 64:
        raise ValueError("Need 1..64 events")
    for cycles, oe, data, sample, wait in events:
        if not (1 <= cycles <= 1024 and 0 <= oe < 16 and 0 <= data < 16
                and sample in (0,1) and wait in (0,1)):
            raise ValueError("Event field out of range")
        yield ((cycles-1)<<10) | (wait<<9) | (sample<<8) | (oe<<4) | data

def uart(byte):
    # 12 MHz, 115200 baud, nearest whole clock per bit
    return [(104,1,b,0,0) for b in [1,0]+[(byte>>i)&1 for i in range(8)]+[1]]

def spi(byte):
    events = [(6,11,8,0,0)]
    for i in reversed(range(8)):
        b = (byte>>i)&1
        events += [(6,11,b,0,0),(6,11,b|2,1,0)]
    return events + [(6,11,byte&1,0,0),(6,11,8,0,0)]

def probe(address):
    if not 0 <= address < 128:
        raise ValueError("Expected 7-bit address")
    # Open drain. Change data only after pulling SCL low.
    events = [(60,4,0,0,0)]
    old = 4
    for bit in [int(c) for c in f'{address:07b}01']: # write then release ACK
        sda = 0 if bit else 4
        events += [(6,old|2,0,0,0),(54,sda|2,0,0,0),(60,sda,0,0,1)]
        old = sda
    events[-1] = (60,0,0,1,1)
    return events + [(6,2,0,0,0),(54,6,0,0,0),(60,4,0,0,1),(60,0,0,0,1)]

if __name__ == '__main__':
    from pathlib import Path
    for name,events in [('uart',uart(0x53)),('spi',spi(0x96)),('probe',probe(0x50))]:
        Path(name+'.hex').write_text(''.join(f'{w:07x}\n' for w in assemble(events)))
