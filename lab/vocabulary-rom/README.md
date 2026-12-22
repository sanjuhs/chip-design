# What does an extra 36 KiB buy?

A vocabulary table can map token IDs to low-dimensional vectors for both input and output. Should those vectors use the same projection into the language model's hidden space? For RWKV-7 World 1.5B, allowing separate input and output projections reduced held-out loss by **0.0949 bits per byte** after 5,000 matched updates. Both variants still failed all three small Python generation checks and repeated phrases in English.

## Replay the measurements

Run `python3 analyze.py` here. It checks every image size in [results.csv](results.csv), exercises the INT4 codec on synthetic blocks, and recomputes the byte-weighted scores from three aggregate losses. Lower bits per byte (BPB) is better.

| Token tables and projections | Extra steps | Size | Overall BPB |
|---|---:|---:|---:|
| Original teacher, independent FP16 tables | — | 512 MiB | 0.8929 |
| 16,384 tokens, rank 16, shared INT4 | 0 | 162 KiB | 2.2835 |
| 16,384 tokens, rank 32, shared INT4 | 0 | 324 KiB | 2.0962 |
| 8,192 tokens, rank 32, shared INT4 | 0 | 180 KiB | 2.1585 |
| 8,192 tokens, rank 32, shared INT4 | 5,000 | 180 KiB | 1.5603 |
| 8,192 tokens, rank 32, split INT4 | 5,000 | 216 KiB | 1.4654 |

The first trial trained the vocabulary factors for 194 updates while freezing the model body. Halving rank from 32 to 16 at 16,384 tokens cost 0.1873 BPB, exceeding the 0.10 target. The second trial cloned the 8,192-token model. Both arms saw the same new minibatches and schedule. The shared arm gained 0.5982 BPB with more training alone. Compare the **last two rows** to isolate the additional projection.

## Byte accounting

A shared model of rank R stores V × R token values and R × 2,048 projection values. Splitting adds another R × 2,048. Each group of 32 values needs 16 bytes of signed codes and a two-byte FP16 scale. At rank 32 the extra projection therefore costs 36 KiB. Body weights, tokenizer data and runtime state are excluded.

[analyze.py](analyze.py) includes a scalar reference codec for one matrix. The first value occupies the low nibble. Codes span −7 through 7 and all little-endian scales follow the packed codes. The original evaluation reloaded the packed images. This offline replay uses aggregate results and synthetic values.

## Evaluation record

The saved runs used the January 2025 World v3 checkpoint, 236 reset excerpts, 56,849 English bytes from WikiText-2 raw test, and 25,713 Python plus 20,960 C bytes from held-out CPython 3.13.2 files. Each CSV loss is a sum in natural-log units. Divide by ln(2) and by the total UTF-8 bytes to compare tokenizations. The initial teacher uses rank zero in the CSV as a marker for its dense tables.

The original 5,000-draw paired bootstrap resampled English paragraphs and source files within each domain. The final shared-minus-split interval was 0.0859–0.1057 BPB at 95%. It reflects sample uncertainty for one training schedule. The table retains domain totals, so the interval and generation checks cannot be rerun from this export.
