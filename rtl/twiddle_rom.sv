`timescale 1ns/1ps
module twiddle_rom (
    input  wire [4:0]  addr,
    output reg  signed [15:0] re,
    output reg  signed [15:0] im
);
    reg [31:0] rom [0:31];
    reg [1023:0] fname;

    initial begin
        if (!$value$plusargs("TWIDDLES=%s", fname))
            fname = "twiddles.mem";
        $readmemh(fname, rom);
    end

    always @(*) begin
        re = rom[addr][31:16];
        im = rom[addr][15:0];
    end
endmodule