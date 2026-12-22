// A row comprises one or more valid beats; row_first starts a new dot product.
// Each byte supplies five ternary coefficients. Unused coefficients and
// activation lanes on the last beat are zero-filled by the stream packer.
module trit_stream #(
    parameter integer BYTES = 4,
    parameter integer SCALE = 1,
    parameter bit WITH_INT4 = 0,
    parameter bit WITH_INT8 = 0
)(
    input wire clk, input wire reset, input wire valid,
    input wire row_first, input wire row_last, input wire int4_mode, input wire int8_mode,
    input wire [8*BYTES-1:0] weights,
    input wire [40*BYTES-1:0] activations,
    input wire signed [31:0] scale_q24,
    input wire signed [31:0] act_gain_q16,
    output reg result_valid,
    output reg signed [31:0] dot_out,
    output wire signed [31:0] value_q16
);
    localparam integer LANES = 5 * BYTES;
    localparam integer SLOTS = 1 << $clog2(LANES);
    wire [2*LANES-1:0] decoded;
    wire signed [31:0] tree [1:2*SLOTS-1];
    wire use8 = WITH_INT8 && int8_mode;
    wire use4 = WITH_INT4 && int4_mode && !use8;

    for (genvar b = 0; b < BYTES; b++) begin : decode
        trit_decode dec(weights[8*b +: 8], decoded[10*b +: 10]);
    end

    for (genvar k = 0; k < LANES; k++) begin : lane
        wire signed [7:0] x = activations[8*k +: 8];
        // Sign-extend before negation so -(-128) fits.
        wire signed [31:0] sx = {{24{x[7]}}, x};
        wire [1:0] trit = decoded[2*k +: 2];
        wire signed [31:0] term = trit == 2'b11 ? -sx :
                                  trit == 2'b01 ?  sx : 32'sd0;

        // Integer modes use the lowest BYTES or 2*BYTES lanes only.
        wire signed [7:0] w8, w4;
        if (WITH_INT8 && k < BYTES)
            assign w8 = weights[8*k +: 8];
        else
            assign w8 = 0;
        if (WITH_INT4 && k < 2*BYTES)
            assign w4 = {{4{weights[4*k+3]}}, weights[4*k +: 4]};
        else
            assign w4 = 0;
        wire signed [7:0] coefficient = use8 ? w8 : w4;
        wire signed [15:0] product = coefficient * x;
        assign tree[SLOTS+k] = use8 || use4 ? {{16{product[15]}}, product} : term;
    end

    for (genvar k = LANES; k < SLOTS; k++) assign tree[SLOTS+k] = 0;
    for (genvar k = 1; k < SLOTS; k++) assign tree[k] = tree[2*k] + tree[2*k+1];

    reg signed [31:0] running;
    wire signed [31:0] sum_next = tree[1] + (row_first ? 32'sd0 : running);
    always @(posedge clk) begin
        if (reset) begin
            running <= 0;
            dot_out <= 0;
            result_valid <= 0;
        end else begin
            result_valid <= valid && row_last;
            if (valid) begin
                running <= sum_next;
                if (row_last) dot_out <= sum_next;
            end
        end
    end

    // Round the signed product to nearest, ties to even, then saturate.
    // For a negative product the arithmetic shift gives floor, so adding
    // one on a large remainder also rounds correctly below zero.
    function automatic signed [31:0] narrow(input signed [63:0] x, input integer shift);
        reg signed [63:0] q;
        begin
            q = x >>> shift;
            if (x[shift-1] && (q[0] || (x & ((64'd1 << (shift-1)) - 1)) != 0))
                q = q + 1;
            if (q > 64'sd2147483647) narrow = 32'sh7fffffff;
            else if (q < -64'sd2147483648) narrow = 32'sh80000000;
            else narrow = q[31:0];
        end
    endfunction

    if (SCALE != 0) begin : scale_output
        reg signed [31:0] gain;
        always @(posedge clk) begin
            if (reset) gain <= 0;
            else if (valid && row_last) gain <= narrow(scale_q24 * act_gain_q16, 16);
        end
        assign value_q16 = narrow(dot_out * gain, 8);
    end else begin : no_scaling
        assign value_q16 = dot_out;
    end
endmodule
