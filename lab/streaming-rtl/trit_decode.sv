// Generate a constant 256-entry table. All divisions happen at elaboration.
// Signed two-bit outputs use 11 for -1, 00 for 0, 01 for +1.
module trit_decode(input wire [7:0] packed_word, output wire [9:0] trits);
    wire [9:0] lut [0:255];
    for (genvar word = 0; word < 256; word++) begin : entry
        for (genvar lane = 0; lane < 5; lane++) begin : digit
            localparam integer BASE3 = (word / (3 ** lane)) % 3;
            assign lut[word][2*lane +: 2] = word >= 243 ? 2'b00 :
                                           BASE3 == 0 ? 2'b11 :
                                           BASE3 == 1 ? 2'b00 : 2'b01;
        end
    end
    assign trits = lut[packed_word];
endmodule
