"""Find the lowest measured perplexity available under a payload budget."""
import argparse
import csv
import math
from pathlib import Path

PARAMETERS = 1_100_048_384


def frontier(rows):
    best = math.inf
    for size, loss, method in sorted(rows):
        if loss < best:
            yield size, math.exp(loss), method
            best = loss


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mb", type=float, help="maximum decimal megabytes")
    budget = parser.parse_args().mb
    if budget is not None and (budget <= 0 or not math.isfinite(budget)):
        parser.error("expected a positive finite capacity")
    with Path(__file__).with_name("results.csv").open() as f:
        rows = [(int(r["payload_bits"]), float(r["nats_per_token"]), r["method"])
                for r in csv.DictReader(f)]
    teacher, = [math.exp(loss) for _, loss, name in rows if name == "bf16_teacher"]
    print("       MB  bits/weight  perplexity  vs teacher  method")
    found = False
    for bits, ppl, method in frontier(rows):
        if budget is None or bits <= budget * 8_000_000:
            found = True
            print(f"{bits/8e6:9.3f} {bits/PARAMETERS:12.6f} {ppl:11.2f}"
                  f" {ppl/teacher:10.2f}x  {method}")
    if not found:
        print("No tested payload fits.")


if __name__ == "__main__":
    main()
