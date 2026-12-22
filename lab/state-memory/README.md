# How much state does an RWKV stream need?

The 1.5B setup carried **12.375 MiB** of FP32 state for one sequence. Packing the recurrent matrices and two token-shift vectors into Q8_0 brought that to **3.287 MiB**. The number of stored state values stays constant as the prompt grows. That says little about which facts the model can retrieve.

Run `python3 analyze.py` for the measured configuration or try `python3 analyze.py --layers 1 --width 64 --head 64` for an illustrative single-head slice. The pure Python calculator rounds no dimensions. It requires complete blocks of 32 values.

## Where the bytes go

Each of 24 layers has 32 heads with a 64 × 64 matrix apiece and two vectors of length 2,048. That gives 24 × 2,048 × (64 + 2) = 3,244,032 values per sequence. Q8_0 packs 32 signed bytes with one two-byte scale, so the payload is 3,446,784 bytes. A single matrix occupies 4,352 bytes before shifts. Weights, workspace, allocator overhead, alignment, saved snapshots and hardware banking all require separate budgets.

## A small recall check

In a local Metal inference experiment, a modified llama.cpp b9620 build rounded the recurrent state between tokens. The same greedy quiz asked for six recorded facts after a short archive and a much longer one. Each question began with a fresh context. These are exact matches from the saved evaluation.

| Weights | State | 293 input tokens | 32,768 input tokens |
|---|---|---:|---:|
| Q6_K | FP32 | 6/6 | 0/6 |
| Q6_K | FP16 | 6/6 | 0/6 |
| Q6_K | Q8_0 | 6/6 | 1/6 |
| Q8_0 | FP32 | 6/6 | 0/6 |
| Q8_0 | FP16 | 6/6 | 0/6 |
| Q8_0 | Q8_0 | 6/6 | 0/6 |

Several long answers asked for unavailable tools. One exact match on a single long quiz cannot establish an advantage for lower precision. These historical counts describe one scenario. The calculator reproduces the storage arithmetic only.
