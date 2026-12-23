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
