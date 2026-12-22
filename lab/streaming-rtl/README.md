# Three weight formats on one four-byte stream

How much arithmetic fits behind a 32-bit weight port? This experiment feeds one signed dot-product engine **20 ternary weights, eight INT4 weights or four INT8 weights per accepted beat**. A separate scalar unit models fixed-point operations used around those dots. A host still schedules operations and supplies activations, scales and weights.

## Try it locally

Run `python3 check.py` from this directory with Python 3.9+ and Icarus Verilog (`iverilog` and `vvp`). The program generates synthetic inputs and mathematical lookup tables in a temporary directory.

```text
PASS 256 decoder inputs and 709 stream cycles
PASS 131 scalar cases
```

The original design and this compact version passed the same Python reference checks. They include all byte patterns, valid gaps, consecutive rows, a reset during a row, signed extrema, rounding ties, saturation and every scalar opcode. This is a sampled regression for the arithmetic beyond the byte decoder.

## Follow a row

1. [trit_decode.sv](trit_decode.sv) builds a constant table at elaboration. Digits 0, 1 and 2 mean −1, 0 and +1 respectively. Five base-three digits fit in one byte because 3⁵ = 243. Digits arrive least significant first. Byte 0 gives five negative weights, 121 gives five zeros and 242 gives five positive weights. Reserved bytes 243–255 decode to zeros.
2. [stream.sv](stream.sv) pairs each weight with a signed eight-bit activation, starting at the low end of each bus. Ternary lanes negate, skip or pass the activation. Integer lanes multiply signed operands. A balanced adder tree reduces the terms into a 32-bit running sum. The host must bound that sum to avoid overflow.
3. Assert `valid` and `row_first` to start, then `valid` and `row_last` to finish. Both row flags may be high on a one-beat row. Hold the format constant within a row and zero-pad unused activation lanes. A low `valid` pauses accumulation. The module has no ready signal. Reset is synchronous and discards a partial row.
4. On the final edge the engine captures the dot and the row's gain. The outputs are available with `result_valid` immediately after that edge. The scale calculation rounds ties to even (RNE) and saturates to signed 32 bits at both steps.

```text
gain_Q24  = sat32(RNE(scale_Q24 × act_gain_Q16 / 65536))
value_Q16 = sat32(RNE(dot_out × gain_Q24 / 256))
```

For a one-beat check, set both mode pins low, use weight word `0x797979f2` and supply 1, 2, 3, 4, 5 in the five lowest activation lanes. The dot is 15. With both real scales equal to one (`scale_q24 = 1 << 24`, `act_gain_q16 = 1 << 16`), the output is 983,040 in Q16. Setting only `int4_mode` selects signed nibbles. Setting only `int8_mode` selects signed bytes.

## Scalar reference

[block_tile.sv](block_tile.sv) enables all three formats, holds the stream width at four bytes, and exposes [special.sv](special.sv) in parallel. The two units do not automatically pass data to each other. The scalar unit is a combinational simulation reference. Its wide divider, square root and scale search would need a separate implementation study before deployment.

| Opcodes | Operations |
|---|---|
| 0–3 | Saturating add, subtract, Q16 multiply, running magnitude maximum |
| 4–8 | Wide add, wide multiply, nearest-even division by a positive denominator, unsigned integer square root, signed clamp |
| 9–10 | Convert a nonnegative Q16 peak into a binary16 scale for 127 codes, decode a signed code with that scale |
| 11–13 | Sigmoid and tanh clipped to [−16, 16], exponential clipped to [−1, 0], all with linear interpolation at 1/128 spacing |
| 14–16 | ReLU, signed nibble times a Q24 embedding scale, strict greater-than for first-wins argmax |

Use signed 32-bit inputs for saturating arithmetic. Wide products must fit 64 bits. Scale decoding assumes finite nonnegative half-precision scales.

## What the original experiment measured

In the original RWKV layer experiment, seven feed-forward inputs produced 71,680 raw dots and the same number of scaled Q16 results. Both sets matched the integer reference. The archived comparison used external sequencing. This offline test uses generated operands only.

A separate Yosys 0.33 and ABC run mapped the original **four-byte ternary engine** into SKY130 high-density standard cells at 1.80 V and 25 °C. Enabling row scaling increased mapped cell count from 5,208 to 30,257 and summed cell area from 0.02911 to 0.15937 mm². The wide products in the scaling path were expensive even though ternary terms needed no multipliers.

Those historical figures exclude the scalar unit, memories, I/O, clock and routing. The mapping had no clock target. The compact RTL has been checked with generic tools only. No timing, board throughput or fabricated area is implied.
