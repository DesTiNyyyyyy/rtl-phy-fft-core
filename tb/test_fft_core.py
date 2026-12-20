import os
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read_hex_mem(path):
    vals = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            word = int(line, 16)
            re = (word >> 16) & 0xFFFF
            im = word & 0xFFFF
            if re >= 0x8000:
                re -= 0x10000
            if im >= 0x8000:
                im -= 0x10000
            vals.append((re, im))
    return vals


@cocotb.test()
async def test_fft_bit_exact(dut):
    stim = read_hex_mem(os.path.join(ROOT, "vectors", "stimulus.mem"))
    exp = read_hex_mem(os.path.join(ROOT, "vectors", "expected.mem"))
    assert len(stim) == 64 and len(exp) == 64

    cocotb.start_soon(Clock(dut.clk, 10, units="ns").start())

    dut.rst_n.value = 0
    dut.start.value = 0
    dut.din_valid.value = 0
    dut.din_re.value = 0
    dut.din_im.value = 0

    for _ in range(3):
        await RisingEdge(dut.clk)
    dut.rst_n.value = 1
    await RisingEdge(dut.clk)

    # Pulse start
    dut.start.value = 1
    await RisingEdge(dut.clk)
    dut.start.value = 0

    # Wait until din_ready
    while int(dut.din_ready.value) == 0:
        await RisingEdge(dut.clk)

    # Feed 64 samples
    for i in range(64):
        dut.din_valid.value = 1
        dut.din_re.value = stim[i][0]
        dut.din_im.value = stim[i][1]
        await RisingEdge(dut.clk)
    dut.din_valid.value = 0

    # Collect 64 outputs
    got = []
    timeout = 1000
    while len(got) < 64 and timeout > 0:
        await RisingEdge(dut.clk)
        if int(dut.dout_valid.value) == 1:
            re = to_signed16(dut.dout_re.value)
            im = to_signed16(dut.dout_im.value)
            got.append((re, im))
        timeout -= 1

    assert len(got) == 64, f"Expected 64 outputs, got {len(got)}"

    mismatches = 0
    for idx, ((gre, gim), (ere, eim)) in enumerate(zip(got, exp)):
        if gre != ere or gim != eim:
            mismatches += 1
            dut._log.error(
                f"[{idx}] got ({gre},{gim}) expected ({ere},{eim})"
            )
    assert mismatches == 0, f"{mismatches} mismatches out of 64"
    dut._log.info("Bit-exact match on all 64 samples!")


def to_signed16(val) -> int:
    v = int(val) & 0xFFFF
    return v - 0x10000 if v >= 0x8000 else v