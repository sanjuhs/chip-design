"""Recompute storage and bits/byte from aggregate negative log-likelihoods."""
import csv
import math
import struct
from pathlib import Path

ENGLISH_BYTES, PYTHON_BYTES, C_BYTES = 56849, 25713, 20960
WIDTH = 2048


def image_bytes(vocab, rank, bits=4, projection="shared"):
    if projection == "teacher":
        if (vocab, rank, bits) != (65536, 0, 16):
            raise ValueError("teacher uses two separate dense FP16 tables")
        return 2 * vocab * WIDTH * 2
    if projection not in ("shared", "split") or bits not in (4, 16):
        raise ValueError("unsupported projection or precision")
    if min(vocab, rank) <= 0 or (vocab * rank) % 32:
        raise ValueError("token table must contain complete groups of 32 values")
    count = (vocab + WIDTH * (2 if projection == "split" else 1)) * rank
    return count * 2 if bits == 16 else count // 32 * 18


def pack(values):
    """Pack one matrix, in row-major order, with scales after all codes."""
    if len(values) == 0 or len(values) % 32 or not all(map(math.isfinite, values)):
        raise ValueError("expected complete groups of 32 finite weights")
    codes = bytearray()
    scales = bytearray()
    for start in range(0, len(values), 32):
        block = values[start:start + 32]
        raw = struct.pack("<e", max(max(map(abs, block)) / 7, 2 ** -24))
        scales.extend(raw)
        scale, = struct.unpack("<e", raw)
        q = [max(-7, min(7, round(x / scale))) & 15 for x in block]
        codes.extend(a | b << 4 for a, b in zip(q[::2], q[1::2]))
    return bytes(codes + scales)


def unpack(image):
    if len(image) == 0 or len(image) % 18:
        raise ValueError("invalid matrix length")
    end = len(image) // 18 * 16
    out = []
    for i, (scale,) in enumerate(struct.iter_unpack("<e", image[end:])):
        if not math.isfinite(scale) or scale <= 0:
            raise ValueError("invalid scale")
        for byte in image[16*i:16*i+16]:
            for value in (byte & 15, byte >> 4):
                if value == 8:
                    raise ValueError("unused -8 code")
                out.append((value if value < 8 else value - 16) * scale)
    return out


def main():
    example = [-7, 7, -1, 0] * 8 + [0] * 32 + [3.5, -3.5] * 16
    image = pack(example)
    assert image[:2] == bytes([0x79, 0x0f]) and unpack(image) == example
    assert len(image) == 54
    print("projection vocab rank extra_steps bits     KiB English    code overall")
    with Path(__file__).with_name("results.csv").open() as f:
        for row in csv.DictReader(f):
            v, r, steps, bits = (int(row[k]) for k in ("vocab", "rank", "extra_steps", "bits"))
            mode = row["projection"]
            size = image_bytes(v, r, bits, mode)
            assert size == int(row["rom_bytes"]), row
            eng = float(row["english_nats"]) / math.log(2)
            code = (float(row["python_nats"]) + float(row["c_nats"])) / math.log(2)
            code_bytes = PYTHON_BYTES + C_BYTES
            total = (eng + code) / (ENGLISH_BYTES + code_bytes)
            print(f"{mode:<10} {v:5} {r:4} {steps:11} {bits:4} {size//1024:7}"
                  f" {eng/ENGLISH_BYTES:7.4f} {code/code_bytes:7.4f} {total:7.4f}")


if __name__ == "__main__":
    main()
