module tb;
    reg clk = 0, reset, valid, row_first, row_last, int4_mode, int8_mode;
    reg [31:0] weights;
    reg [159:0] activations;
    reg signed [31:0] scale_q24, act_gain_q16;
    wire result_valid;
    wire signed [31:0] dot_out, value_q16;
    reg [4:0] op;
    reg signed [63:0] a, b;
    wire signed [63:0] result;
    block_tile dut(.*);

    reg [7:0] packed_word;
    wire [9:0] trits;
    trit_decode decoder(.*);

    integer fd, count;
    reg [5:0] flags;
    reg [9:0] expected_trits;
    reg signed [31:0] expected_dot, expected_value;
    reg signed [63:0] expected_result;
    initial begin
        fd = $fopen("test.txt", "r");
        if (!fd) $fatal(1, "Missing test file");
        for (int i = 0; i < 256; i++) begin
            packed_word = i[7:0];
            if ($fscanf(fd, "%h", expected_trits) != 1) $fatal(1, "Missing byte");
            #1;
            if (trits !== expected_trits) $fatal(1, "Decoder mismatch %0d", i);
        end
        if ($fscanf(fd, "%d", count) != 1 || count <= 0) $fatal(1, "Missing beats");
        for (int i = 0; i < count; i++) begin
            if ($fscanf(fd, "%h %h %h %h %h %h %h",
                    flags,
                    weights, activations, scale_q24, act_gain_q16,
                    expected_dot, expected_value) != 7) $fatal(1, "Bad beat");
            {reset, valid, row_first, row_last, int4_mode, int8_mode} = flags;
            #1 clk = 1;
            #1 clk = 0;
            if (result_valid !== (!reset && valid && row_last) ||
                dot_out !== expected_dot || value_q16 !== expected_value)
                $fatal(1, "Beat %0d got %d %d expected %d %d",
                       i, dot_out, value_q16, expected_dot, expected_value);
        end
        $display("PASS 256 decoder inputs and %0d stream cycles", count);
        if ($fscanf(fd, "%d", count) != 1 || count <= 0) $fatal(1, "Missing ALU cases");
        for (int i = 0; i < count; i++) begin
            if ($fscanf(fd, "%h %h %h %h", op, a, b, expected_result) != 4)
                $fatal(1, "Bad ALU case");
            #1;
            if (result !== expected_result)
                $fatal(1, "op %0d a=%0d b=%0d got %0d expected %0d",
                       op, a, b, result, expected_result);
        end
        $display("PASS %0d scalar cases", count);
        $fclose(fd);
    end
endmodule
