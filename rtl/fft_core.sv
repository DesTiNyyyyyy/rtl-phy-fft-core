`timescale 1ns/1ps
module fft_core (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        start,
    input  wire        din_valid,
    input  wire signed [15:0] din_re,
    input  wire signed [15:0] din_im,
    output wire        din_ready,
    output wire        dout_valid,
    output wire signed [15:0] dout_re,
    output wire signed [15:0] dout_im,
    output wire        done
);
    localparam IDLE    = 3'd0;
    localparam LOAD    = 3'd1;
    localparam COMPUTE = 3'd2;
    localparam DRAIN   = 3'd3;
    localparam DONE    = 3'd4;

    reg [2:0] state;
    reg [5:0] cnt;
    reg [2:0] stage;
    reg [4:0] bf_idx;

    reg signed [15:0] mem_re [0:63];
    reg signed [15:0] mem_im [0:63];

    function automatic [5:0] bitrev6(input [5:0] x);
        integer i;
        begin
            for (i = 0; i < 6; i = i + 1)
                bitrev6[i] = x[5 - i];
        end
    endfunction

    // Address generation for current (stage, bf_idx)
    reg [5:0] half;
    reg [4:0] group;
    reg [4:0] k_idx;
    reg [6:0] ia, ib;
    reg [4:0] tw_idx;

    always @(*) begin
        half  = 6'd1 << stage;
        group = bf_idx >> stage;
        k_idx = bf_idx & (half - 6'd1);
        ia    = (group << (stage + 1)) + k_idx;
        ib    = ia + half;
        tw_idx = k_idx << (5 - stage);
    end

    // Twiddle ROM
    wire signed [15:0] tw_re, tw_im;
    twiddle_rom u_rom (
        .addr(tw_idx),
        .re(tw_re),
        .im(tw_im)
    );

    // Butterfly
    wire signed [15:0] bf_a_re, bf_a_im, bf_b_re, bf_b_im;
    butterfly u_bf (
        .a_re(mem_re[ia]),
        .a_im(mem_im[ia]),
        .b_re(mem_re[ib]),
        .b_im(mem_im[ib]),
        .w_re(tw_re),
        .w_im(tw_im),
        .out_a_re(bf_a_re),
        .out_a_im(bf_a_im),
        .out_b_re(bf_b_re),
        .out_b_im(bf_b_im)
    );

    assign din_ready  = (state == LOAD);
    assign dout_valid = (state == DRAIN);
    assign dout_re    = mem_re[cnt];
    assign dout_im    = mem_im[cnt];
    assign done       = (state == DONE);

    integer i;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            state  <= IDLE;
            cnt    <= 6'd0;
            stage  <= 3'd0;
            bf_idx <= 5'd0;
            for (i = 0; i < 64; i = i + 1) begin
                mem_re[i] <= 16'sd0;
                mem_im[i] <= 16'sd0;
            end
        end else begin
            case (state)
                IDLE: begin
                    if (start) begin
                        state <= LOAD;
                        cnt   <= 6'd0;
                    end
                end

                LOAD: begin
                    if (din_valid) begin
                        mem_re[bitrev6(cnt)] <= din_re;
                        mem_im[bitrev6(cnt)] <= din_im;
                        if (cnt == 6'd63) begin
                            state  <= COMPUTE;
                            stage  <= 3'd0;
                            bf_idx <= 5'd0;
                        end else begin
                            cnt <= cnt + 6'd1;
                        end
                    end
                end

                COMPUTE: begin
                    mem_re[ia] <= bf_a_re;
                    mem_im[ia] <= bf_a_im;
                    mem_re[ib] <= bf_b_re;
                    mem_im[ib] <= bf_b_im;

                    if (bf_idx == 5'd31) begin
                        bf_idx <= 5'd0;
                        if (stage == 3'd5) begin
                            state <= DRAIN;
                            cnt   <= 6'd0;
                        end else begin
                            stage <= stage + 3'd1;
                        end
                    end else begin
                        bf_idx <= bf_idx + 5'd1;
                    end
                end

                DRAIN: begin
                    if (cnt == 6'd63) begin
                        state <= DONE;
                    end else begin
                        cnt <= cnt + 6'd1;
                    end
                end

                DONE: begin
                    state <= IDLE;
                end

                default: state <= IDLE;
            endcase
        end
    end
endmodule