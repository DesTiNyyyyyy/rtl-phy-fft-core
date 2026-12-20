import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from golden_fft import (
    N_FFT,
    make_twiddles_q15,
    quantize_q15,
    golden_fft64,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VEC_DIR = os.path.join(ROOT, "vectors")
os.makedirs(VEC_DIR, exist_ok=True)


def pack_32(re: int, im: int) -> str:
    return f"{(re & 0xFFFF):04x}{(im & 0xFFFF):04x}"


def main():
    rng = np.random.default_rng(42)

    # 1. Twiddle ROM
    tw_re, tw_im = make_twiddles_q15(total_bits=16)
    with open(os.path.join(VEC_DIR, "twiddles.mem"), "w") as f:
        for r, i in zip(tw_re, tw_im):
            f.write(pack_32(r, i) + "\n")

    # 2. Stimulus: sum of complex tones, quantized to Q1.15
    t = np.arange(N_FFT)
    x = (
        0.35 * np.exp(1j * 2 * np.pi * 5 * t / N_FFT)
        + 0.25 * np.exp(1j * 2 * np.pi * 19 * t / N_FFT + 0.7)
        + 0.15 * (rng.standard_normal(N_FFT) + 1j * rng.standard_normal(N_FFT))
    )
    stim_re = quantize_q15(x.real, 16)
    stim_im = quantize_q15(x.imag, 16)

    with open(os.path.join(VEC_DIR, "stimulus.mem"), "w") as f:
        for r, i in zip(stim_re, stim_im):
            f.write(pack_32(int(r), int(i)) + "\n")

    # 3. Expected output from golden model
    exp_re, exp_im = golden_fft64(
        stim_re.tolist(), stim_im.tolist(), tw_re, tw_im, total_bits=16
    )
    with open(os.path.join(VEC_DIR, "expected.mem"), "w") as f:
        for r, i in zip(exp_re, exp_im):
            f.write(pack_32(r, i) + "\n")

    print("Generated vectors in:", VEC_DIR)


if __name__ == "__main__":
    main()