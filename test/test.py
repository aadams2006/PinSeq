"""Black-box test shared by RTL and the Tiny Tapeout gate simulation."""
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge

@cocotb.test()
async def pulse(dut):
    dut.ena.value = 1
    dut.rst_n.value = 0
    dut.ui_in.value = 0
    dut.uio_in.value = 255
    cocotb.start_soon(Clock(dut.clk, 83334, unit="ps").start())

    async def drive(value, n=4):
        dut.ui_in.value = value
        for _ in range(n):
            await FallingEdge(dut.clk)

    await drive(0)
    dut.rst_n.value = 1
    await drive(0)
    for word in [(7 << 10) | 0x111, 0x10]:
        for i in range(5):
            d = word >> (5*i) & 31
            await drive(d)
            await drive(d|32)
            await drive(d)
    await drive(64, 3)
    for _ in range(8):
        assert int(dut.uio_oe.value) & 15 == 1
        assert int(dut.uio_out.value) & 1
        await drive(0, 1)
    assert int(dut.uio_out.value) & 1 == 0
    assert int(dut.uo_out.value) == 1
    await drive(128)
    assert int(dut.uio_oe.value) & 15 == 0

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pinseq as p


@cocotb.test()
async def protocols(dut):
    """Drive only external pins. No access to instruction RAM or PC."""
    dut.ena.value = 1
    dut.rst_n.value = 0
    dut.ui_in.value = 0
    dut.uio_in.value = 255
    cocotb.start_soon(Clock(dut.clk, 83334, unit="ps").start())

    async def clock(n=1):
        for _ in range(n):
            await FallingEdge(dut.clk)

    async def load(words):
        dut.ui_in.value = 128
        dut.uio_in.value = 255
        await clock(4)
        dut.ui_in.value = 0
        await clock(4)
        for word in words:
            for offset in range(0,25,5):
                d = word >> offset & 31
                dut.ui_in.value = d
                await clock(2)
                dut.ui_in.value = d | 32
                await clock(3)
                assert out() & 64
                dut.ui_in.value = d
                await clock(3)
                assert not out() & 64
        dut.ui_in.value = 64
        await clock(3)
        dut.ui_in.value = 0

    def out():
        return int(dut.uio_out.value)

    def done():
        assert not out() & 48, hex(out())
        return int(dut.uo_out.value)

    await clock(5)
    dut.rst_n.value = 1
    await load(p.manchester(255))
    for i in range(96):
        assert out() & 17 == 16 + (i % 12 < 6)
        await clock()
    done()

    for mode in range(4):
        await load(p.spi(0x96,mode))
        idle, phase = divmod(mode,2)
        prev = idle
        observed = []
        for t in range(114):
            v = out()
            assert v & 48 == 16
            s = v >> 1 & 1
            if v & 8:
                assert s == idle
            elif s != prev and (s != idle) != bool(phase):
                observed.append(v & 1)
                dut.uio_in.value = 4 if 0x3d >> (8-len(observed)) & 1 else 0
            prev = s
            await clock()
        assert observed == [1,0,0,1,0,1,1,0]
        assert done() == 0x3d

    await load(p.receive())
    await clock(12)
    for bit in [0,1,1,0,0,1,0,1,0,1]:
        dut.uio_in.value = 4*bit
        await clock(104)
    assert done() == 0xca  # 0x53 arrives least significant bit first

    for read, reject, fast in [(False,False,False),(True,False,True),(False,True,True),(True,True,False)]:
        await load(p.i2c(0x50,None if read else 0x96,read,fast))
        last = 1
        rises = []
        for t in range(3000):
            if not out() & 16:
                break
            oe = int(dut.uio_oe.value) & 15
            assert not (oe & out())
            scl = int(not (oe & 2))
            pos = len(rises)
            peer = 1
            if pos == 8 or (pos == 17 and not read):
                peer = int(reject)
            if read and not reject and 9 <= pos <= 16:
                peer = (0xb6 >> (16-pos)) & 1
            if scl and not last:
                rises.append(int(not (oe & 4)) & peer)
            if scl and last and rises:
                peer = rises[-1]
            dut.uio_in.value = scl*2 + (int(not (oe & 4)) & peer)*4
            last = scl
            await clock()
        assert rises[:8] == [1,0,1,0,0,0,0,int(read)], rises
        assert len(rises) == (10 if reject else 19), rises
        if not reject:
            assert rises[9:17] == p.bits(0xb6 if read else 0x96)
            assert rises[17] == int(read)
        if read and reject:
            assert out() & 48 == 32
        else:
            assert done() == (1 if reject else 0xb6 if read else 0)
        assert int(dut.uio_oe.value) & 15 == 0

    await load(p.jtag([1]*5+[0],[0]*6))
    for pulse in range(6):
        for level in (0,2):
            assert out() & 15 == (8 if pulse < 5 else 0) | level
            await clock(6)
    await clock(6)
    assert done() == 63

    await load(p.pixels(0x113355))
    for bit in f"{0x113355:024b}":
        for cycle in range(15):
            assert out() & 17 == 16 + (cycle < (9 if bit == '1' else 4))
            await clock()
    for _ in range(4200):
        assert out() & 17 == 16
        await clock()
    done()

    await load([p.event(1)]*64)
    assert out() & 128
    await clock(64)
    done()
    await load([p.branch(63,0)])
    await clock()
    assert out() & 48 == 32
    assert int(dut.uio_oe.value) & 15 == 0
    await load([])
    assert out() & 48 == 32
