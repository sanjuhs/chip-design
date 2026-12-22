"""Compute live RWKV state bytes, including block scales and two shift vectors."""
import argparse


def footprint(layers, width, head):
    if min(layers, width, head) <= 0 or width % head or head % 32:
        raise ValueError("use positive dimensions, head divides width, head multiple of 32")
    matrix_values = layers * (width // head) * head * head
    shifts = layers * width * 2
    n = matrix_values + shifts
    return {"FP32": n * 4, "FP16": n * 2, "Q8_0": (n // 32) * 34}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--layers", type=int, default=24)
    parser.add_argument("--width", type=int, default=2048)
    parser.add_argument("--head", type=int, default=64)
    args = parser.parse_args()
    try:
        sizes = footprint(args.layers, args.width, args.head)
    except ValueError as exc:
        parser.error(str(exc))
    print("format      bytes      MiB    saved vs FP32")
    for fmt, size in sizes.items():
        print(f"{fmt:6} {size:10,d} {size/2**20:8.3f} {1-size/sizes['FP32']:16.2%}")


if __name__ == "__main__":
    main()
