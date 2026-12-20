import os
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from golden_fft import (
    N_FFT,
    make_twiddles_q15,
    quantize_q15,
    golden_fft64,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES_DIR = os.path.join(ROOT, "results")
os.makedirs(RES_DIR, exist_ok=True)


def sqnr_db(ref: np.ndarray, test: np.ndarray) -> float:
    err = ref - test
    p_sig = np.mean(np.abs(ref) ** 2)
    p_err = np.mean(np.abs(err) ** 2)
    if p_err == 0:
        return 200.0
    return float(10.0 * np.log10(p_sig / p_err))


def run_fixed(x: np.ndarray, bits: int):
    stim_re = quantize_q15(x.real, bits)
    stim_im = quantize_q15(x.imag, bits)
    tw_re, tw_im = make_twiddles_q15(total_bits=bits)
    out_re, out_im = golden_fft64(
        stim_re.tolist(), stim_im.tolist(), tw_re, tw_im, total_bits=bits
    )
    scale = float(1 << (bits - 1))
    return (np.array(out_re) + 1j * np.array(out_im)) / scale


def main():
    rng = np.random.default_rng(123)
    t = np.arange(N_FFT)

    # Два тона + слабый шум; амплитуда в пределах Q1.15
    x = (
        0.40 * np.exp(1j * 2 * np.pi * 5 * t / N_FFT)
        + 0.25 * np.exp(1j * 2 * np.pi * 19 * t / N_FFT + 0.7)
        + 0.02 * (rng.standard_normal(N_FFT) + 1j * rng.standard_normal(N_FFT))
    )
    max_abs = max(np.max(np.abs(x.real)), np.max(np.abs(x.imag)))
    if max_abs > 0.8:
        x *= 0.8 / max_abs

    # Референс float64 (масштаб 1/N, как в RTL с >>1 на стадию)
    ref = np.fft.fft(x) / N_FFT

    out16 = run_fixed(x, 16)
    out8 = run_fixed(x, 8)

    # --- Панель 1: спектр ---
    freqs = np.fft.fftshift(np.arange(-N_FFT // 2, N_FFT // 2))
    spec_ref = 20 * np.log10(np.fft.fftshift(np.abs(ref)) + 1e-12)
    spec_16 = 20 * np.log10(np.fft.fftshift(np.abs(out16)) + 1e-12)
    spec_8 = 20 * np.log10(np.fft.fftshift(np.abs(out8)) + 1e-12)

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))

    ax = axes[0]
    ax.plot(freqs, spec_ref, "-", linewidth=2, label="Float64 FFT")
    ax.plot(freqs, spec_16, "--", linewidth=1.5, label="Fixed Q1.15 (16-bit)")
    ax.plot(freqs, spec_8, ":", linewidth=1.5, label="Fixed Q1.7 (8-bit)")
    ax.set_xlabel("FFT bin")
    ax.set_ylabel("Magnitude (dB)")
    ax.set_title("64-point FFT spectrum (two tones + noise)")
    ax.grid(True, linestyle="--", alpha=0.5)
    ax.legend()
    ax.set_ylim(-80, 5)

    # --- Панель 2: SQNR vs разрядность ---
    bit_widths = list(range(6, 17))
    sqnrs = [sqnr_db(ref, run_fixed(x, b)) for b in bit_widths]

    ax = axes[1]
    ax.plot(bit_widths, sqnrs, "o-", linewidth=2, label="Golden model (>>1 per stage)")
    # Теоретическая идеальная линия 6.02 дБ/бит, привязанная к точке 16 бит
    ideal = [sqnrs[-1] + 6.02 * (b - bit_widths[-1]) for b in bit_widths]
    ax.plot(bit_widths, ideal, "--", label="Ideal ~6.02 dB/bit slope")
    ax.set_xlabel("Fixed-point total bits (Q1.(B-1))")
    ax.set_ylabel("SQNR (dB)")
    ax.set_title("SQNR vs bit width (vs float64 FFT)")
    ax.grid(True, linestyle="--", alpha=0.5)
    ax.legend()
    ax.annotate(
        "6 stages x >>1 without guard bits:\neffective resolution loss ~6 bits",
        xy=(10, sqnrs[bit_widths.index(10)]),
        xytext=(6.5, sqnrs[-1] - 10),
        arrowprops=dict(arrowstyle="->", color="gray"),
        fontsize=9,
        color="dimgray",
    )

    fig.tight_layout()
    out_path = os.path.join(RES_DIR, "fft_evaluation.png")
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)

    print("Bit widths:", bit_widths)
    print("SQNR (dB): ", [f"{v:.1f}" for v in sqnrs])
    print("Saved:", out_path)


if __name__ == "__main__":
    main()