# Chip design experiments

How much of a language model can fit once the weights, recurrent state and arithmetic all compete for space? Two useful places to start are the [W13 story replay](https://github.com/sanjuhs/tiny-stories-silicon) and the [W14 placement results](lab/campaign/). The first shows how simulated hardware scored the options before the host sampled a token. The second shows why a design that produced the right scores still failed to fit.

**What you can run here.** The lab includes two RTL simulations and five offline analyses. Each linked folder gives the command and the scope of its checks. Training results, circuit areas and accelerator timings are archived measurements. The scripts check calculations from selected records. They do not rerun the original campaigns.

## TinyStories from model to layout

Bits per byte (BPB) measures how much surprise the model assigns to each UTF-8 byte. Lower is better. Compare scores only on matching text with the same scoring rules. The [campaign tables](lab/campaign/) distinguish software models, packed arithmetic and development runs.

| Experiment | What changed | What happened |
|---|---|---|
| Goal A | Compare 16 low-bit architectures under a common ceiling of 72 ROM and eight SRAM banks. | After 32.8 million training tokens on TinyStories v1, learned two-bit RWKV scored 0.8637 BPB versus 0.8872 for the mixed ternary and INT4 baseline. The bank counts were design budgets. |
| W8 | Reuse one recurrent block across passes. | A Wishbone simulation returned 639 matching bytes across 151 frames. Software still supplied recurrent residuals. The I/O shell ran out of time during detailed routing. |
| W13 | Give the output projection independent weights and refit the final normalization. | On matched scoring, the extra 40,960 parameters helped lower BPB from 0.518404 to 0.513238. In the story replay the host ran the recurrent model and RTL computed the 4,096 vocabulary scores per step. |
| W14 | Move recurrent inference into an autonomous six-pass RTL core. | The frozen model scored 0.463076 BPB on 5,000 stories. The first simulated input matched all 4,096 reference logits. The first placement needed 3.626 mm² of standard cells and had just 1.976 mm² of legal rows. A revised map also failed. |
| W15 | Try fewer memory banks and four independent compute blocks. | The 64-bank student reached 0.530913 BPB on 192 development stories after 262 million token draws. It missed the 0.475 development threshold. The holdout stayed sealed. |
| W16 and W17 | Test lower state precision and selective weight precision. | W16's six-bit matrix state cost 0.004657 BPB versus eight bits in one comparison. W17's Fisher-selected ternary and INT4 model scored 0.484978 BPB on the canonical split. Its area budget remained an estimate. |

The [Goal A training code](https://github.com/sanjuhs/tiny-stories-silicon/tree/main/bakeoff) also explores generated weights. In a separate archived TinyStories V2 comparison, a diagonal-core hypernetwork scored 0.583949 BPB versus 0.616026 for the direct Engram model. That result belongs to a different training run and dataset from the first screen. The [W14 core](https://github.com/sanjuhs/tiny-stories-silicon/tree/main/w14) has its own simulation instructions. The placement figures above refer to the archived integration.

## Smaller experiments you can inspect here

| Question | Result | Local evidence |
|---|---|---|
| How many coefficients fit in a 32-bit beat? | Twenty ternary, eight INT4 or four INT8 weights. The test covers all 256 decoder inputs and 17 scalar operations. | [Streaming RTL and testbench](lab/streaming-rtl/) |
| Can two-input gates predict characters? | The hardened circuit scored 25.78% on held-out characters. A bigram baseline scored 28.50%. | [Learned gates and RTL replay](lab/gate-student/) |
| Does a smaller recurrent state preserve recall? | Packing RWKV 1.5B state reduced 12.375 MiB to 3.287 MiB. All six configurations struggled on the long quiz, including FP32. | [State calculator and recall counts](lab/state-memory/) |
| Is an extra projection worth 36 KiB? | Splitting RWKV input and output projections improved packed loss from 1.5603 to 1.4654 BPB. Both students failed three Python generation checks. | [Vocabulary ROM codec and scores](lab/vocabulary-rom/) |
| Can a small generator recover a pretrained model? | A distilled 7.414 MB TinyLlama representation reached 125.74 perplexity. Direct INT4 reached 14.18 at 584.536 MB. Lower is better. | [Compression and perplexity analysis](lab/hypernetwork/) |
| Does faster placement shorten the whole job? | On Ariane133, isolated placement took 41.58 s on 16 CPU threads and 5.62 s with an H100. Post-floorplan wall time changed from 2,049.09 s to 2,030.42 s in one pair of runs. | [Stage timings](lab/cpu-gpu/) and [benchmark repository](https://github.com/sanjuhs/chip-flow-gpu-bench) |

## Other archived trials

- **Copying names.** A learned copy head raised balanced two-name accuracy from 51.5% to 56.8% across 66 stories with a cue 192–255 tokens back. It increased loss on 512 other stories by 0.0846 bits per character.
- **Fixed arithmetic.** Sharing repeated sums in a binary feed-forward tile saved about 29% of routed cell area compared with the programmable version. That comparison covers one tile.
- **Mask ROM.** A 256 Kib bank study examined periphery, routing channels and extracted bitline coupling. The read-clock estimate depended on slow-corner circuit simulations.

These three studies are summarized here without their original fixtures. For related hands-on work, [MacroGen SRAM Lab](https://github.com/sanjuhs/macrogen-sram-lab) compares two layouts for the same 8 KiB scratchpad. [RouteVoice](https://github.com/sanjuhs/routevoice) follows a speech model into a routed 180 nm compute block.
