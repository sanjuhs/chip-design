"""Check arithmetic and compare matching records without loading any checkpoints."""

import csv
import json
import math
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent
SLICES = {6200: (192, 149912), 10000: (5000, 3952130),
          15000: (1000, 793580), 18000: (1000, 815219)}


def rows(name):
    with (ROOT / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def index(records, keys, count):
    result = {tuple(r[k] for k in keys): r for r in records}
    assert len(records) == len(result) == count
    return result


def main():
    if not __debug__:
        raise SystemExit("Run Python without -O to enable checks")
    soft = index(rows("software.csv"), ("model", "variant"), 63)
    packed = index(rows("packed.csv"), ("series", "model", "skip"), 27)
    curve = index(rows("w15-development.csv"), ("arm", "step"), 13)
    for r in [*soft.values(), *packed.values()]:
        assert SLICES[int(r["skip"])] == (int(r["stories"]), int(r["utf8_bytes"]))
        assert 0 < float(r["bpb"]) < 10
    for r in soft.values():
        assert int(r["skip"]) == 10000 and int(r["targets"]) == 991224
        bpb = float(r["nats_per_token"]) * int(r["targets"]) / (math.log(2) * int(r["utf8_bytes"]))
        assert math.isclose(bpb, float(r["bpb"]), rel_tol=1e-12)
        assert int(r["passes"]) % int(r["blocks"]) == 0
    w12 = "w12_L1_sh88_x3"
    assert soft[w12, "initial"]["bpb"] == soft[w12, "repro_w13"]["bpb"]
    trunk, head = soft[w12, "dx2"], soft["w13_L1x3_headB", "dx2"]
    assert int(head["params"]) - int(trunk["params"]) == 128 * 320
    print(f'W13 head B improvement: {float(trunk["bpb"]) - float(head["bpb"]):.6f} BPB')
    for r in curve.values():
        assert int(r["targets"]) == int(r["step"]) * 16384
        assert all(math.isfinite(float(r[k])) and float(r[k]) > 0 for k in ("identity_bpb", "fitted_bpb"))
    assert min(float(r["fitted_bpb"]) for r in curve.values()) > 0.475
    delta = float(curve["scratch", "12000"]["fitted_bpb"]) - float(curve["warm", "12000"]["fitted_bpb"])
    print(f"W15 warm-start improvement at 12,000 updates: {delta:.6f} development BPB")
    hw = json.loads((ROOT / "hardware.json").read_text())
    w = hw["w14_frozen"]
    assert not w["frequency_qualified"] and not w["reference_residuals"]
    assert hw["w8_wishbone"]["reference_residuals"]
    assert w["programmed_bytes"] <= w["rom_banks"] * w["bank_bytes"]
    assert "-".join(map(str, w["block_state_bits"])) == packed["fixed", "w14_frozen_1024", "10000"]["matrix_bits"]
    periods = w["warm_intervals_clocks"]
    assert len(periods) == 20 and mean(periods[:3]) == 4628100
    counted = sum(w["first_token_stage_clocks"].values())
    assert counted - w["cold_start_to_last_byte"] == 3
    print(f"W14 first 3 warm intervals: {mean(periods[:3]):,.0f} clocks. All 20: {mean(periods):,.1f}")
    layout = w["first_map"]
    gap = layout["logic_mm2"] - layout["legal_rows_mm2"]
    assert gap > 0 and not layout["placement_passed"] and not w["revised_map"]["placement_passed"]
    print(f"W14 first map exceeded legal rows by {gap:.6f} mm²")
    print(f"PASS {len(soft)} software scores, {len(packed)} packed scores, {len(curve)} development points")


if __name__ == "__main__":
    main()
