`default_nettype none

// Gate word = {left input index, right input index, four truth-table bits}.
module gate_bank #(parameter COUNT = 192, parameter FILE = "next_state.hex") (
    input  wire [255:0] inputs,
    output wire [COUNT-1:0] outputs
);
    reg [19:0] gates [0:COUNT-1];
    initial $readmemh(FILE, gates);

    for (genvar i = 0; i < COUNT; i = i + 1) begin : gate
        wire [7:0] left  = gates[i][19:12];
        wire [7:0] right = gates[i][11:4];
        wire [3:0] truth = gates[i][3:0];
        assign outputs[i] = truth[{inputs[left], inputs[right]}];
    end
endmodule

module student (
    input  wire clk, reset, enable,
    input  wire [4:0] symbol,
    output wire [4:0] prediction
);
    reg [63:0] codes [0:31];
    initial $readmemh("code.hex", codes);
    wire [63:0] code = codes[symbol];
    reg [191:0] state;
    wire [191:0] next_state;
    wire [383:0] votes;

    gate_bank memory({state, code}, next_state);
    gate_bank #(.COUNT(384), .FILE("vote.hex")) readout({next_state, code}, votes);

    always @(posedge clk) begin
        if (reset) state <= 0;
        else if (enable) state <= next_state;
    end

    function [3:0] count_votes(input [11:0] group);
        integer k;
        begin
            count_votes = 0;
            for (k = 0; k < 12; k = k + 1)
                count_votes = count_votes + group[k];
        end
    endfunction

    // Binary tournament. Equal scores advance the lower symbol ID.
    wire [3:0] score [1:63];
    wire [4:0] index [1:63];
    for (genvar s = 0; s < 32; s = s + 1) begin : leaves
        assign score[32+s] = count_votes(votes[12*s +: 12]);
        assign index[32+s] = s;
    end
    for (genvar j = 1; j < 32; j = j + 1) begin : compare
        wire left_wins = score[2*j] >= score[2*j+1];
        assign score[j] = left_wins ? score[2*j] : score[2*j+1];
        assign index[j] = left_wins ? index[2*j] : index[2*j+1];
    end
    assign prediction = index[1];
endmodule

`default_nettype wire
