# How much language quality survives extreme compression?

The smallest tested representation of TinyLlama-1.1B-Chat-v1.0 used just **0.228 MB**. Its coordinate-only neural network predicted weights from their addresses. The resulting perplexity was **45,065.68**, worse than uniform prediction over 32,000 tokens. Small files alone made a poor design objective.

Run `python3 analyze.py` to show every improvement in perplexity as storage grows. Try `python3 analyze.py --mb 8` to cap the budget at eight decimal megabytes. The last printed row is the lowest measured perplexity within that budget. [results.csv](results.csv) contains 28 candidate and reference rows from the saved TinyLlama runs. The repeated teacher timing run is omitted.

| Representation | Payload, MB | Perplexity |
|---|---:|---:|
| Coordinate MLP | 0.228 | 45,065.68 |
| Rank 12, weight fitting | 1.165 | 27,570.57 |
| Rank 12, distilled | 1.165 | 238.17 |
| Rank 96, weight fitting | 7.414 | 23,642.83 |
| Rank 96, distilled | 7.414 | 125.74 |
| Rank 128, distilled | 8.964 | 127.97 |
| Grouped INT4 | 584.536 | 14.18 |
| BF16 teacher | 2,200.097 | 12.76 |

Distillation was more useful here than a small rank increase. At rank 96 the shared factors reached **9.86 times** teacher perplexity even after 812,800 training-token exposures. Rank 128 spent more bytes without improving the score. The trial used one initialization per configuration.

## Reading the numbers

The saved GPU experiments scored the first 64 contiguous blocks of 256 tokens in the WikiText-2 raw test split. Each block reset context and contributed 255 predictions, totaling 16,320. Exponentiating the mean negative log-likelihood in nats gives perplexity. Smaller is better. A separate validation slice selected distilled checkpoints.

The payload counts encoded matrices, codes, scales, biases and unchanged normalization parameters across 1,100,048,384 original parameters. The forward pass used BF16 operations. Tokenizer, KV state, activations, container overhead and training machinery are excluded. These results measure storage and language loss. A chip implementation would also need to account for decoding logic and memory access.
