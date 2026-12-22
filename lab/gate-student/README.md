# A character predictor built from two-input gates

Can a small Boolean circuit learn next-character prediction from a language model's replies? This student correctly predicted **759 of 2,944 held-out characters (25.78%)**. Predicting the most common training character scored 20.31%. A simple bigram model reached **28.50%**. The circuit learned a pattern, but the bigram model captured more of it.

## Run it

From this directory, run `python3 check.py` with Python 3.9+ and Icarus Verilog (`iverilog` and `vvp`). The check uses temporary files. It drives all 32 symbols, then a seeded sequence with stalls and synchronous resets. It compares 1,024 predictions and 1,024 complete state transitions with a Python implementation. It also prints the model's greedy continuation of `the shop `. The repeated word is a real failure mode.

## Follow one character

1. A five-bit ID selects a learned 64-bit code in [code.hex](code.hex). IDs start with space, then lowercase a–z, followed by period, comma, question mark, exclamation point and apostrophe.
2. Each of 192 gates reads two bits from the current state and code combined. The resulting bits form the candidate state.
3. A second bank reads the **candidate** state and the same code. Each symbol gets 12 votes. The highest population count wins, with the lowest ID breaking ties.

In [next_state.hex](next_state.hex) and [vote.hex](vote.hex) each five-digit hex word holds two eight-bit input indices followed by four truth-table bits. Indices 0–63 select code bits, and 64–255 select state bits. Input pair 00 selects bit zero. Pair 11 selects bit three.

[student.v](student.v) produces its combinational prediction **before** the active edge. Sample it with the input symbol stable. An enabled rising edge commits the candidate state. Synchronous reset wins over enable. A stalled cycle holds state while the combinational output still follows the input.

## What was measured

The original run fitted differentiable truth tables to 60 sampled RWKV 1.5B replies about 20 flavours and hardened the decisions to bits. Twelve replies about four other flavours formed the test set. No teacher weights enter this circuit.

The files here encode the learned tables from that run in compact form. The original unrolled RTL and this version passed the same 1,024-cycle reference check. The test checks execution on synthetic inputs. The held-out accuracy comes from the saved training evaluation and requires the original dataset to measure again.
