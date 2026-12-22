# TinyStories experiment index

How much prediction quality survives after we budget for weights, recurrent state and the circuit that uses them? W13 isolates the effect of its output head. W14 shows why a good model score and a working simulation can still lead to a failed layout.

This index collects **103 measurements** from three sets of experiments, plus selected RTL and placement counters. Run `python3 check.py` here with Python 3.9+ to verify the tables offline. The script recomputes all 63 software scores from recorded losses and checks matched comparisons, slice sizes, training counts, cycle averages and the first placement shortfall. It does not rerun training or physical design.

## From a looped block to W13

[software.csv](software.csv) contains 63 evaluations across W7, W8 and W10–W16. Each scored the same 5,000 stories from the [TinyStories V2 GPT-4 validation file](https://huggingface.co/datasets/roneneldan/TinyStories/tree/main), starting at zero-based index 10,000. These were 991,224 targets in 3,952,130 UTF-8 bytes. The scorer starts each story from zero state with a separator, predicts every text token and omits the ending separator.

**Bits per byte (BPB)** equals mean natural-log loss per target × target count ÷ (UTF-8 bytes × ln 2). Lower is better. It measures predictive likelihood. A lower score alone cannot establish coherence, silicon area or throughput.

| Comparison on the same text | BPB | Interpretation |
| --- | ---: | --- |
| W8 L1, 320 channels, eight passes | 0.511249 | The block weights are shared. Each pass has its own state. |
| W12 L1, shared 8-bit state, initial | 0.518164 | The W13 reproduction returned the same score. |
| W12 L1, shared state, dx2 | 0.518404 | Matched control for head B. |
| W13 head B, dx2 | 0.513238 | The untied projection adds 40,960 parameters. The final layer norm was also refit. |
| W14 ladder, six independent 256-channel INT4 blocks | 0.462002 | A software architecture comparison, separate from the frozen RTL model below. |
| W15 A1 → A2 | 0.522430 → 0.557636 | Generating the feed-forward up-projection hurt this width-512 comparison. |
| W16 L2b, 8-bit → 6-bit matrix state | 0.503274 → 0.507931 | Both runs use 8-bit shifts and rounded scales. |

The W13 head improved on its matched control by **0.005166 BPB**. The initial W13 export scored 0.524298 with half-precision vocabulary scales. The `dx2` scorer kept those 4,096 scales in FP32. See the [W13 training code and scorer](https://github.com/sanjuhs/tiny-stories-silicon/tree/main/training) for the actual five-stage lineage. Other rows include comparisons, rescoring and later alternatives. They are not all ancestors of W13.

The CSV pairs model names with evaluation variants. `params` counts model parameters before bit packing. `blocks` counts distinct weight sets and `passes` counts their uses per token. Zero state bits mean that write-back quantization was disabled. W16's `float` tag refers to state precision. Its block weights remain quantized. `m6v8s1` and `m8v8s1` set matrix and vector widths and enable scale rounding. The generated field flags fixed FFN matrices or hash-based sharing. Early sequential runs are marked legacy because their cache could apply per-matrix ternary weights despite an INT4 configuration. The other early format labels are reconstructed from saved flags. The table includes single-seed and repeated evaluations on reused text.

## From packed weights to a circuit

[packed.csv](packed.csv) contains 27 evaluations. The `packed` series includes the W17 Fisher-selected ternary/INT4 candidate and the ten-pass W8 comparison. The `fixed-screen` series tests fixed-point variants including Fisher, linear-feedback shift register (LFSR) patterns, five-bit matrix state and two-bit output calibration (Q2). The `fixed` series records the two integration candidates. The matrix field lists widths in pass order, or one value when uniform.

| Candidate | Canonical BPB | Additional BPB | Extra slice starts at |
| --- | ---: | ---: | ---: |
| W17 Fisher mixed precision | 0.484978 | 0.487005 | 18,000 |
| Ten-pass W8, fixed operators | 0.472574 | 0.473273 | 18,000 |
| W14 frozen step 1,024, fixed operators | 0.463076 | 0.464211 | 15,000 |

The canonical slice is the same 5,000 stories as above. The extra slices each contain 1,000 stories but cover different text, with 815,219 bytes at 18,000 and 793,580 bytes at 15,000. Compare only matching slices and account for different arithmetic. W8 here has ten passes, distinct from the eight-pass W8 L1 training run.

[hardware.json](hardware.json) records how far integration went.

- **W8** returned 639 matching bytes across a 151-frame Wishbone replay. Software supplied recurrent residuals.
- **W14** used an autonomous RTL core and behavioral memory banks with the trained image. The first input matched six post-attention residuals and 4,096 logits. Cold start through the last byte of `Once` took 4,640,400 clocks. The recorded stage counters sum to three clocks more than that interval. Both figures are preserved. The first three warm intervals averaged 4,628,100 clocks and all 20 saved intervals averaged 4,621,714.7. No clock frequency was qualified.
- **Placement failed.** The first W14 map required 3.625621 mm² of standard cells with only 1.9761353 mm² of legal rows. A revised map also failed. Its recipe and RTL changed, so the area difference cannot be attributed to frequency alone. See the [published W14 record](https://sanjayprasadhs.com/research/w14-replay-and-placement.txt) and [review RTL](https://github.com/sanjuhs/tiny-stories-silicon/tree/main/w14). The public replay uses later RTL with the trained step-1,024 image. It produced the first four bytes in 2,743,532 simulated clocks and matched 17 bytes of software output. The archived counters above refer to the earlier build.

## A smaller W15 implementation study

[w15-development.csv](w15-development.csv) tracks 13 checkpoints on 192 development stories starting at index 6,200, with 149,912 bytes. Separate from the software W15 series, it compares two 60-ROM students with three shared blocks and a 64-ROM student with four independent blocks. Identity and fitted columns compare the output correction before and after fitting on 96 separate calibration stories.

At 12,000 matched updates, a warm start improved the 60-bank student's calibrated score by 0.048910 BPB over training from scratch. The four-block student reached 0.530913 at 262,144,000 token draws. None passed the 0.475 development threshold. The holdouts stayed sealed.

## Evidence boundary

The software table selects scalar fields from saved raw-text scorer results. The packed table draws from the paired W17 evaluations, W8 candidate manifest, W14 fixed-point screen and step-1,024 freeze. The W15 curves come from two verified checkpoint summaries. Hardware counters come from the W8 decision record and W14 autonomous cycle and placement reports. The index excludes raw text, private logs, model payloads and physical design libraries. The arithmetic checks establish internal consistency. They cannot independently reproduce unpublished runs.
