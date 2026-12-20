SIM ?= icarus
TOPLEVEL_LANG ?= verilog

VERILOG_SOURCES = \
    $(PWD)/../rtl/twiddle_rom.sv \
    $(PWD)/../rtl/butterfly.sv \
    $(PWD)/../rtl/fft_core.sv

TOPLEVEL = fft_core
MODULE = test_fft_core

COMPILE_ARGS += -g2012
PLUSARGS += +TWIDDLES=$(PWD)/../vectors/twiddles.mem

include $(shell cocotb-config --makefiles)/Makefile.sim