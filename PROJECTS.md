# Where should the weights live?

**Sanjay Prasad H S** · Chip Design · Ten projects for a hardware review

I started with a small language model and a constraint. Could its weights, working memory and arithmetic fit on a 10 mm² die? That led to a second question. If the weights never change, how much of the memory system can we remove by wiring the weights directly into the datapath?

For a short review, pick one experiment. I’d love to know **which register, memory port or pipeline stage you would remove first, and which test would catch a mistake.**

The [Chip Design lab](https://github.com/sanjuhs/chip-design) brings these experiments together. Start with [103 measurements](https://github.com/sanjuhs/chip-design/tree/main/lab/campaign) to see what changed between models, or [run the seven lab checks](https://github.com/sanjuhs/chip-design/blob/main/check.sh) to inspect the arithmetic and small circuits.

## Three places to start

### 01 · Fixed logic versus SRAM

[actual-neural-silicon](https://github.com/sanjuhs/actual-neural-silicon) · **Physical design**

For a tiny ternary network, a weight of −1 means subtract, +1 means add and zero can eliminate a connection. Compare the [RTL generator](https://github.com/sanjuhs/actual-neural-silicon/blob/main/gen/gen_rtl.py) with the [area, timing and power results](https://github.com/sanjuhs/actual-neural-silicon/blob/main/docs/03_results.md). The GF180MCU and SKY130 results come from EDA tools. Advanced-node numbers are projections.

**Review question** — At equal throughput, where do routing and adder costs outweigh the memory reads saved? The [same-model study](https://github.com/sanjuhs/actual-neural-silicon/blob/main/docs/06_same_model.md) connects this question back to TinyStories.

### 02 · W13 and the 10 mm² storyteller

[tiny-stories-silicon](https://github.com/sanjuhs/tiny-stories-silicon) · **Host-assisted RTL simulation**

I gave W13 the prompt *“Once upon a time, there was a little robot named Chip.”* The first generated token was “ Ch”. The next was “ip”. Each choice drew on 4,096 scores returned by the simulated vocabulary circuit.

### Follow a token through the FPGA design

The [integer RWKV host](https://github.com/sanjuhs/tiny-stories-silicon/blob/main/fpga/model/w13_int_ref.py) runs eight passes through a shared block. It sends 128 signed bytes and a shift to the [vocabulary head](https://github.com/sanjuhs/tiny-stories-silicon/blob/main/fpga/arty/vocab_head.v). That circuit reads 524,288 four-bit weights and computes 4,096 scores. The host samples one token and starts again.

The target is an **Arty A7-100T**. With seed 11, 188 requests produced 173 new tokens and an end marker. All **770,048 scores** matched the integer reference. These are local Verilator results. The board, USB bridge and AWS PCIe hardware still need physical testing.

[Run the simulation](https://github.com/sanjuhs/tiny-stories-silicon/tree/main/fpga) · [Recorded choices](https://github.com/sanjuhs/tiny-stories-silicon/blob/main/fpga/evidence/story.json) · [Board guide](https://github.com/sanjuhs/tiny-stories-silicon/blob/main/fpga/arty/BOARD.md)

### Where to look in the RTL

The [W13 controller](https://github.com/sanjuhs/tiny-stories-silicon/blob/main/rtl/w13_inference_core.vh) schedules the baseline, tiled and alternating-bank experiments. The [MAC](https://github.com/sanjuhs/tiny-stories-silicon/blob/main/rtl/w13_mac_engine.v) uses a loop to describe eight parallel lanes. Trace one [signed dot product](https://github.com/sanjuhs/tiny-stories-silicon/blob/main/rtl/w13_dot.vh) through its pipeline. The [W14 core](https://github.com/sanjuhs/tiny-stories-silicon/blob/main/w14/rtl/w14_caravel_core.sv) is a later design with its own controller, memory interfaces, sampler and [test suite](https://github.com/sanjuhs/tiny-stories-silicon/tree/main/w14).

**Review question** — The host reads all 4,096 scores to sample from eight candidates. What state would a streaming top-eight selector need to preserve ties and reproduce the same decisions?

### Reproduce W13 and W14

The [W13 tensors and tokenizer](https://github.com/sanjuhs/tiny-stories-silicon/tree/main/weights/w13) and [five-stage training recipe](https://github.com/sanjuhs/tiny-stories-silicon/tree/main/training) are public. With the [simulation tools installed](https://github.com/sanjuhs/tiny-stories-silicon/blob/main/README.md), run these commands from TinyStories Silicon.

`bash simulate.sh story` regenerates the Chip story. The host samples directly from the simulated scores. Change the prompt to generate a different story.

`bash simulate.sh fabrics` checks 17 trained matrices on each of three designs. All 8,704 rows per design matched. This bench controls memory addresses and input vectors. The W13 controller tests still use synthetic activations.

`bash simulate.sh w14` lets the later core choose and feed back its own tokens. The first six attention outputs and all 4,096 initial scores matched software. The RTL produced the 17 bytes “Once upon a time,” through Wishbone.

`bash simulate.sh tiled-story` puts the three designs in the story loop. Each computed 7,333,504 rows across all 17 learned matrices. The host feeds the hardware sums forward, manages the recurrent state and samples the next token. See [why the story and the packing experiment round weights differently](https://github.com/sanjuhs/tiny-stories-silicon/blob/main/sim/FABRICS.md).

### Did tiling save wire?

[The routing reports](https://github.com/sanjuhs/tiny-stories-silicon/tree/main/physical) show that the first tiled layout used 1.53% more total wire than baseline. V2 alternated memory banks and changed their geometry and spacing. Wire length fell from 2.59 m to 1.67 m inside the same die outline. All three variants missed setup in some timing corners.

### The earlier 10 mm² study

The [Lily story](https://github.com/sanjuhs/tiny-stories-silicon/blob/main/bakeoff/results/stage1/fewstate_rwkv_2bit_v2048_copy/sample_story.txt) used a different RWKV model in software. Its 3.44 million parameters would occupy 55.04 Mbit at FP16. The [compressed estimate](https://github.com/sanjuhs/tiny-stories-silicon/blob/main/bakeoff/results/stage1/fewstate_rwkv_2bit_v2048_copy/budget.json) was 9.25 Mbit before bank rounding. The separate [placement study](https://github.com/sanjuhs/tiny-stories-silicon/blob/main/custom/results/floorplan_sky130/floorplan_verified.json) below budgets 62 ROMs and six SRAMs using abstract footprints.

[Research article](https://sanjayprasadhs.com/research/tiny-stories.html) · [W14 replay and placement limits](https://sanjayprasadhs.com/research/w14-replay-and-placement.txt)

### 03 · MacroGen SRAM Lab

[macrogen-sram-lab](https://github.com/sanjuhs/macrogen-sram-lab) · **Memory architecture and placement**

Can changing the shape of memory rescue a floorplan? MacroGen explores how tools generate and integrate macros. This public experiment holds an 8 KiB scratchpad constant while changing how it is banked. Word 256 lives in bank 0, row 256 with four banks. With eight banks it moves to bank 1, row 0.

Four larger banks fit the compact core. Eight smaller banks squeeze between reserved channels. Both versions of the [SystemVerilog scratchpad](https://github.com/sanjuhs/macrogen-sram-lab/blob/main/scratchpad.sv) passed **100,352 read comparisons each**. The [placement script](https://github.com/sanjuhs/macrogen-sram-lab/blob/main/floorplan.py) uses synthetic dimensions. Routing and timing remain open.

**Review question** — Would the extra return multiplexer and wiring outweigh the placement advantage of eight banks?

## From speech models to chip tools

### 04 · RouteVoice

[routevoice](https://github.com/sanjuhs/routevoice) · **Speech projection on GF180**

Read the [paper corrections](https://github.com/sanjuhs/routevoice/blob/main/paper/REVIEW-2026-10-28.md) alongside the [artifact index](https://github.com/sanjuhs/routevoice/blob/main/paper/ARTIFACTS.md). The routed projection engine performs 409,600 MACs in 4,165 cycles. Slew, capacitance and fanout remain open problems. The [speech demo](https://routing-module-180.vercel.app/models) runs in software. Start at the [projection pipeline generator](https://github.com/sanjuhs/routevoice/blob/main/routing-voice-chip-design/overnight-20261014/finish-1023/w10-route/pipe2/make_engine.py) and [FPGA capacity study](https://github.com/sanjuhs/routevoice/blob/main/routing-voice-chip-design/overnight-20261014/finish-1023/w12-synth/FPGA-CAPACITY.md).

### 05 · VoltRoll

[voltroll](https://github.com/sanjuhs/voltroll) · **Circuit simulation**

The [GPU results](https://github.com/sanjuhs/voltroll/blob/main/docs/gpu-suite.md) show why the workload matters. For 4,096 independent simplified 6T cells, the median fell from 778.43 ms with CPU OpenCL capped at four threads to 16.70 ms on an A100. In a coupled SKY130A comparison, CPU KLU took 14.10 s and the GPU-assisted run took 16.81 s, including five CPU fallbacks. [Read the research notes](https://sanjayprasadhs.com/research/voltroll.html).

### 06 · Chip flow GPU benchmarks

[chip-flow-gpu-bench](https://github.com/sanjuhs/chip-flow-gpu-bench) · **Placement and EDA performance**

The Ariane133 global placement step took 41.58 s on 16 Xeon threads and 5.62 s with H100 acceleration. Check the wirelength and total runtime columns before extrapolating that 7.4× step speedup to the rest of the flow.

## Model experiments behind the hardware

### 07 · Neural Forge

[Neural-Forge](https://github.com/sanjuhs/Neural-Forge) · **Low-bit architecture search**

The [experiment archive](https://github.com/sanjuhs/Neural-Forge/blob/main/results/diversity/EXPERIMENTS.md) explores how to spend a fixed memory budget. The primary hybrid achieved 0.538237 bits per character on a held-out set and 0.541836 on a second set. The [confidence controller](https://github.com/sanjuhs/Neural-Forge/tree/main/lab/gatertl) has isolated RTL checks. Whole-chip cycle counts remain estimates.

### 08 · Ternary language model

[ternary-llm-experiment](https://github.com/sanjuhs/ternary-llm-experiment) · **Quantization**

The [quantization contract](https://github.com/sanjuhs/ternary-llm-experiment/blob/main/docs/COMPLETE_QUANTIZATION_CONTRACT.md) details which activations and weights use three values and where more precision survives. Read it before estimating multiplier count from the packed storage width.

### 09 · Recurrent state versus attention

[Recurrent-vs-transformer-a-study](https://github.com/sanjuhs/Recurrent-vs-transformer-a-study) · **State memory**

Some tasks need only a single state bit. Others reveal which earlier record matters after the model has already discarded information. Compare the [retrieval bounds](https://github.com/sanjuhs/Recurrent-vs-transformer-a-study/blob/main/FOUNDATIONS.md) and [trained readers](https://github.com/sanjuhs/Recurrent-vs-transformer-a-study/blob/main/RECURRENCE.md) before deciding what to keep in SRAM.

## In development

### 10 · Pocket Pet AI

[pocket-pet-ai](https://github.com/sanjuhs/pocket-pet-ai) · **in development (WIP)**

## Further modeling work

The [MiniCPM voice interface](https://github.com/sanjuhs/minicpm-voice-live/blob/main/app/page.tsx) compares BF16 and guarded ternary variants. The [Tiny Toybox](https://github.com/sanjuhs/tiny-toybox-fireboy-minicpm) connects a vision-language model to control policies. [robo-pup-decision-model](https://github.com/sanjuhs/robo-pup-decision-model) covers simulated robot control. [NN_training](https://github.com/sanjuhs/NN_training) and [train_model_vibe_v1](https://github.com/sanjuhs/train_model_vibe_v1) explore audio-driven facial motion.
