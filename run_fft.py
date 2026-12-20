import os
import shutil
import sys
from pathlib import Path

try:
    from cocotb_tools.runner import get_runner
except ImportError:
    from cocotb.runner import get_runner

ROOT = Path(__file__).resolve().parent
TB_DIR = ROOT / "tb"
BUILD_DIR = ROOT / "sim_build"


def main():
    # Чтобы Python гарантированно нашёл test_fft_core
    sys.path.insert(0, str(TB_DIR))
    old_pp = os.environ.get("PYTHONPATH", "")
    parts = [str(TB_DIR), str(ROOT)]
    if old_pp:
        parts.append(old_pp)
    os.environ["PYTHONPATH"] = os.pathsep.join(parts)

    # Копируем twiddles.mem туда, откуда его может прочитать ROM
    tw_src = ROOT / "vectors" / "twiddles.mem"
    BUILD_DIR.mkdir(exist_ok=True)
    for dst_dir in (TB_DIR, BUILD_DIR, ROOT):
        dst_dir.mkdir(exist_ok=True)
        shutil.copy(tw_src, dst_dir / "twiddles.mem")

    os.environ["SIM"] = "icarus"
    runner = get_runner("icarus")

    runner.build(
        sources=[
            ROOT / "rtl" / "twiddle_rom.sv",
            ROOT / "rtl" / "butterfly.sv",
            ROOT / "rtl" / "fft_core.sv",
        ],
        hdl_toplevel="fft_core",
        build_args=["-g2012"],
        build_dir=BUILD_DIR,
        always=True,
    )

    runner.test(
        hdl_toplevel="fft_core",
        test_module="test_fft_core",
        test_dir=TB_DIR,
    )


if __name__ == "__main__":
    main()