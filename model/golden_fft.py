import numpy as np

N_FFT = 64
LOG2_N = 6


def bitrev6(x: int) -> int:
    return int(f"{x:06b}"[::-1], 2)


def clip_signed(x: int, total_bits: int) -> int:
    q_min = -(1 << (total_bits - 1))
    q_max = (1 << (total_bits - 1)) - 1
    if x > q_max:
        return q_max
    if x < q_min:
        return q_min
    return x


def quantize_q15(x: np.ndarray, total_bits: int = 16) -> np.ndarray:
    """Float -> signed Q1.(total_bits-1) integer."""
    scale = float(1 << (total_bits - 1))
    q = np.round(x * scale).astype(np.int64)
    q_min = -(1 << (total_bits - 1))
    q_max = (1 << (total_bits - 1)) - 1
    return np.clip(q, q_min, q_max)


def make_twiddles_q15(total_bits: int = 16):
    """
    32 twiddle factors W_64^k = exp(-j * 2*pi*k/64), k=0..31.
    Quantized to Q1.(total_bits-1), cos(0) clipped to q_max.
    """
    k = np.arange(N_FFT // 2)
    angles = -2.0 * np.pi * k / N_FFT
    re = quantize_q15(np.cos(angles), total_bits)
    im = quantize_q15(np.sin(angles), total_bits)
    return re.tolist(), im.tolist()


def golden_fft64(in_re, in_im, tw_re, tw_im, total_bits: int = 16):
    """
    Bit-exact integer Radix-2 DIT FFT, 64 points.
    Scaling: 1/2 per stage (>>1), total 1/64.
    tw_re, tw_im: length 32.
    """
    frac = total_bits - 1
    mem_re = [0] * N_FFT
    mem_im = [0] * N_FFT

    # Load with bit-reversal
    for i in range(N_FFT):
        br = bitrev6(i)
        mem_re[br] = int(in_re[i])
        mem_im[br] = int(in_im[i])

    # 6 stages
    for stage in range(LOG2_N):
        half = 1 << stage
        group_size = half << 1
        num_bf = N_FFT // 2
        for bf in range(num_bf):
            group = bf >> stage
            k = bf & (half - 1)
            ia = group * group_size + k
            ib = ia + half
            tw_idx = k << (5 - stage)

            a_re, a_im = mem_re[ia], mem_im[ia]
            b_re, b_im = mem_re[ib], mem_im[ib]
            w_re, w_im = tw_re[tw_idx], tw_im[tw_idx]

            # complex multiply b * w (exact wide ints)
            p_re = b_re * w_re - b_im * w_im
            p_im = b_re * w_im + b_im * w_re

            # round + arithmetic shift right by frac
            v_re = (p_re + (1 << (frac - 1))) >> frac
            v_im = (p_im + (1 << (frac - 1))) >> frac

            v_re = clip_signed(v_re, total_bits)
            v_im = clip_signed(v_im, total_bits)

            sum_re = a_re + v_re
            sum_im = a_im + v_im
            diff_re = a_re - v_re
            diff_im = a_im - v_im

            # >> 1 (arithmetic shift) matches Verilog sum[16:1]
            mem_re[ia] = sum_re >> 1
            mem_im[ia] = sum_im >> 1
            mem_re[ib] = diff_re >> 1
            mem_im[ib] = diff_im >> 1

    return mem_re, mem_im