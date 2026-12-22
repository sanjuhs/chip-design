// One four-byte streaming dot engine and an independent scalar reference ALU.
// The caller supplies all operands, row boundaries and sequencing.
module block_tile(
    input wire clk, reset, valid, row_first, row_last, int4_mode, int8_mode,
    input wire [31:0] weights,
    input wire [159:0] activations,
    input wire signed [31:0] scale_q24, act_gain_q16,
    output wire result_valid,
    output wire signed [31:0] dot_out, value_q16,
    input wire [4:0] op,
    input wire signed [63:0] a, b,
    output wire signed [63:0] result
);
    trit_stream #(.BYTES(4), .SCALE(1), .WITH_INT4(1), .WITH_INT8(1)) dots (
        .clk, .reset, .valid, .row_first, .row_last, .int4_mode, .int8_mode,
        .weights, .activations, .scale_q24, .act_gain_q16,
        .result_valid, .dot_out, .value_q16
    );
    rwkv_special special(.op, .a, .b, .result);
endmodule
