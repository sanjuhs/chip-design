# Chip Design

I wanted to know whether a language model could tell a story with its weights, working memory and arithmetic on a 10 mm² die. The first question was what to compress. A later question mattered just as much. Could the circuit read the next weight when it needed it?

This is the public lab for those experiments. **[TinyStories Silicon](https://github.com/sanjuhs/tiny-stories-silicon)** is the runnable result. Give W13 a prompt and watch simulated hardware score the next token. This repository keeps the comparisons, smaller circuits and failures that led there.

[Experiment index](EXPERIMENT-INDEX.md) · [Ten related projects](PROJECTS.md) · [Open the illustrated portfolio](https://sanjuhs.github.io/chip-design/)

Save [the HTML file](docs/index.html) and open it locally to step through the story. The charts and all 174 sampling decisions are embedded. Project links open the corresponding source on GitHub.

## Start with the storyteller

| Question | Where to look | What the evidence covers |
|---|---|---|
| Can I change the prompt? | [W13 story instructions](https://github.com/sanjuhs/tiny-stories-silicon#reproduce-the-story-from-a-fresh-clone) and [weights](https://github.com/sanjuhs/tiny-stories-silicon/tree/main/weights/w13) | The host runs eight recurrent passes. A Verilated vocabulary head returns all 4,096 scores per request. The Chip story matched all 770,048 reference scores on both simulated UART and AXI4-Lite. |
| Does tiling work? | [Baseline, tiled and V2 RTL](https://github.com/sanjuhs/tiny-stories-silicon/tree/main/rtl) and [trained matrix bench](https://github.com/sanjuhs/tiny-stories-silicon/blob/main/sim/FABRICS.md) | Run `bash simulate.sh tiled-story` to generate the complete story with all 17 learned matrices. The three designs agreed on 7,333,504 rows each. The host schedules the work and updates state. The ASIC controllers remain prototypes. |
| Can the RTL select its own next token? | [W14 trained simulation](https://github.com/sanjuhs/tiny-stories-silicon/tree/main/w14) | A different six-pass model emitted `Once upon a time,` through Wishbone. Six intermediate vectors and the first 4,096 scores matched software. Subsequent checks cover output bytes. |
| Would it fit and meet timing? | [Three physical studies](https://github.com/sanjuhs/tiny-stories-silicon/tree/main/physical) | V2 reduced routed wire by 35.63% and reported design area by 14.69% at the same die outline. All designs missed setup in some timing corners. |

These are simulations and saved engineering studies. The experiments have yet to establish a working FPGA build, timing closure or fabricated silicon.

## Seven experiments you can check locally

Use Bash, Python 3.10+ and Icarus Verilog with `vvp`. No cloud account, model download or process kit is required.

```sh
git clone https://github.com/sanjuhs/chip-design.git
cd chip-design
bash check.sh
```

| Experiment | What you can check |
|---|---|
| [TinyStories W7–W17](lab/campaign/) | Recompute losses and inspect 103 measurements with their validation splits. Compare W13 head B against its W12 control. |
| [Vocabulary ROM](lab/vocabulary-rom/) | Trade 36 KiB of extra projection storage for a 0.0949 bits-per-byte improvement. Check the INT4 packing. |
| [Recurrent state](lab/state-memory/) | Account for a reduction from 12.375 to 3.287 MiB per stream and explore other dimensions. |
| [Weight generation](lab/hypernetwork/) | Inspect 28 results. The smallest encoding performed worse than uniform prediction. |
| [Gate-based student](lab/gate-student/) | Inspect a character predictor that lost to a bigram model. Check 1,024 predictions and state updates against RTL. |
| [Streaming arithmetic](lab/streaming-rtl/) | Drive ternary, INT4 and INT8 data through the same 32-bit interface. Check the decoder and all 17 scalar operations. |
| [CPU and GPU chip flow](lab/cpu-gpu/) | Trace a 7.40× isolated placement speedup through two full jobs that differed by just 1.009× in wall time. |

The checks replay arithmetic and exercise circuits with local testbenches. The archived training and placement campaigns require their original inputs and tools. [TinyStories Silicon](https://github.com/sanjuhs/tiny-stories-silicon) carries the storyteller simulations, training recipe, model images, test vectors and FPGA adapters in one place.

## Sources and scope

This is a curated export of the research workspace. It includes original source, small runnable examples and selected measurements. It leaves out operational records, intermediate builds, third-party corpora and physical libraries. [Apache 2.0](LICENSE) applies to the original material in this repository. See [NOTICE](NOTICE) and each linked project for its own terms.

I evaluated ChipFoundry’s [CF_SRAM_1024x32](https://github.com/chipfoundry/CF_SRAM_1024x32) for a planned chipIgnite implementation. The [exact SRAM layout reference and notice](https://github.com/chipfoundry/CF_SRAM_1024x32/blob/b722e3dce8696fb75e9e532a27169e0ea836ed5b/lef/CF_SRAM_1024x32.lef#L1-L22) and [official installation example](https://github.com/chipfoundry/caravel_user_sram) are upstream. ChipFoundry and its licensors retain their rights. The public simulations work with behavioral memories.
