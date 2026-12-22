"""Compute CPU/GPU time ratios for three distinct timing boundaries."""
import csv
from pathlib import Path
from statistics import median


def read(name):
    with Path(__file__).with_name(name).open() as f:
        return list(csv.DictReader(f))


def compare(label, rows, field):
    cpu, gpu = ([float(r[field]) for r in rows if r["mode"] == m] for m in ("cpu", "gpu"))
    a, b = median(cpu), median(gpu)
    print(f"{label:31} {len(cpu):2}/{len(gpu):<2} {a:9.3f} {b:9.3f} {a/b:8.3f}x")


def main():
    print("operation                       nCPU/GPU    CPU s     GPU s    ratio")
    samples = read("synthesis.csv")
    for design in dict.fromkeys(row["design"] for row in samples):
        compare(design, [r for r in samples if r["design"] == design], "wall_s")
    samples = read("placement.csv")
    for threads in (1, 4, 8, 16):
        rows = [r for r in samples if r["mode"] == "gpu" or int(r["threads"]) == threads]
        compare(f"placement ({threads} CPU threads)", rows, "placement_s")
        compare(f"placement wall ({threads} CPU threads)", rows, "wall_s")
    flow = read("flow.csv")
    for field, label in [("gp_s", "timing-driven placement"), ("grt_s", "global routing"),
                         ("drt_s", "detailed routing"), ("wall_s", "post-floorplan wall")]:
        compare(label, flow, field)


if __name__ == "__main__":
    main()
