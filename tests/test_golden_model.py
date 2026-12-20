import os
import sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "model"))

from golden_fft import (
    N_FFT,
    bitrev6,
    make_twiddles_q15,
    quantize_q15,
    golden_fft64,
)


def test_bitrev():
    assert bitrev6(0) == 0
    assert bitrev6(1) == 32
    assert bitrev6(32) == 1
    assert bitrev6(63) == 63


def test_impulse_response():
    tw_re, tw_im = make_twiddles_q15(16)
    stim_re = [0] * N_FFT
    stim_im = [0] * N_FFT
    stim_re[0] = 32767  # ~1.0

    out_re, out_im = golden_fft64(stim_re, stim_im, tw_re, tw_im, 16)
    # After 1/64 scaling, all bins should be ~32767/64 = 511..512
    assert all(511 <= v <= 512 for v in out_re)
    assert all(v == 0 for v in out_im)


def test_sqnr_against_numpy():
    rng = np.random.default_rng(0)
    x = 0.4 * (rng.standard_normal(N_FFT) + 1j * rng.standard_normal(N_FFT))
    x /= max(np.max(np.abs(x.real)), np.max(np.abs(x.imag))) * 1.2

    stim_re = quantize_q15(x.real, 16)
    stim_im = quantize_q15(x.imag, 16)
    tw_re, tw_im = make_twiddles_q15(16)
    out_re, out_im = golden_fft64(
        stim_re.tolist(), stim_im.tolist(), tw_re, tw_im, 16
    )

    got = (np.array(out_re) + 1j * np.array(out_im)) / 32768.0
    ref = np.fft.fft(x) / N_FFT
    err = ref - got
    sqnr = 10 * np.log10(np.mean(np.abs(ref) ** 2) / np.mean(np.abs(err) ** 2))
    assert sqnr > 60.0, f"SQNR too low: {sqnr:.2f} dB"