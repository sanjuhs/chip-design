module tb;
    reg clk = 0, reset = 1, enable = 0;
    reg [4:0] symbol = 0;
    wire [4:0] prediction;
    student dut(clk, reset, enable, symbol, prediction);

    reg [215:0] vectors [0:1023];
    string path;
    initial begin
        if (!$value$plusargs("data=%s", path)) $fatal(1, "Missing vectors");
        $readmemh(path, vectors);
        #1 clk = 1;
        #1 clk = 0;
        for (int i = 0; i < 1024; i++) begin
            reset = vectors[i][212];
            enable = vectors[i][208];
            symbol = vectors[i][204:200];
            #1;
            if (prediction !== vectors[i][196:192])
                $fatal(1, "Prediction mismatch at cycle %0d", i);
            clk = 1;
            #1;
            if (dut.state !== vectors[i][191:0])
                $fatal(1, "State mismatch at cycle %0d", i);
            clk = 0;
        end
        $display("Passed 1024 predictions and 1024 state transitions");
    end
endmodule
