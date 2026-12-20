`timescale 1ns/1ps
module butterfly (
    input  wire signed [15:0] a_re,
    input  wire signed [15:0] a_im,
    input  wire signed [15:0] b_re,
    input  wire signed [15:0] b_im,
    input  wire signed [15:0] w_re,
    input  wire signed [15:0] w_im,
    output reg  signed [15:0] out_a_re,
    output reg  signed [15:0] out_a_im,
    output reg  signed [15:0] out_b_re,
    output reg  signed [15:0] out_b_im
);
    reg signed [39:0] p_re, p_im;
    reg signed [39:0] sh_re, sh_im;
    reg signed [15:0] v_re, v_im;
    reg signed [16:0] sum_re, sum_im, diff_re, diff_im;

    always @(*) begin
        p_re = ($signed(b_re) * $signed(w_re)) - ($signed(b_im) * $signed(w_im));
        p_im = ($signed(b_re) * $signed(w_im)) + ($signed(b_im) * $signed(w_re));

        sh_re = (p_re + 40'sd16384) >>> 15;
        sh_im = (p_im + 40'sd16384) >>> 15;

        if (sh_re > 40'sd32767)
            v_re = 16'sd32767;
        else if (sh_re < -40'sd32768)
            v_re = -16'sd32768;
        else
            v_re = sh_re[15:0];

        if (sh_im > 40'sd32767)
            v_im = 16'sd32767;
        else if (sh_im < -40'sd32768)
            v_im = -16'sd32768;
        else
            v_im = sh_im[15:0];

        sum_re  = $signed(a_re) + $signed(v_re);
        sum_im  = $signed(a_im) + $signed(v_im);
        diff_re = $signed(a_re) - $signed(v_re);
        diff_im = $signed(a_im) - $signed(v_im);

        out_a_re = sum_re[16:1];
        out_a_im = sum_im[16:1];
        out_b_re = diff_re[16:1];
        out_b_im = diff_im[16:1];
    end
endmodule