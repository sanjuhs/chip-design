"""Synthetic regression for the four-byte tile. No trained parameters required."""
import math
import random
import struct
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ONE = 1 << 16
MAX = (1 << 31) - 1
MIN = -(1 << 31)


def rne(x, denominator):
    q, r = divmod(x, denominator)
    return q + int(2 * r > denominator or (2 * r == denominator and q % 2))


def sat(x):
    return min(MAX, max(MIN, x))


def signed(x, width):
    return (x + 2**(width - 1)) % (2**width) - 2**(width - 1)


def trits(byte):
    if byte >= 243:
        return [0] * 5
    out = []
    for _ in range(5):
        byte, digit = divmod(byte, 3)
        out.append(digit - 1)
    return out


def coefficients(word, mode):
    if mode == 0:
        return [d for byte in word.to_bytes(4, "little") for d in trits(byte)]
    width = 4 if mode == 2 else 8
    return [signed(word >> i, width) for i in range(0, 32, width)]


def beats():
    # Control bits, weights, activation bus, row scale, activation gain.
    reset, valid, first, last = 32, 16, 8, 4
    full = valid | first | last
    yield reset, 0, 0, 0, 0
    # Positive and negative half-way rounding in both multiplications.
    for x in (1, 3, -1, -3, -128):
        for scale, gain in [(128, ONE), (1, ONE // 2), (3, ONE // 2), (MAX, MAX)]:
            yield full | 1, 1, x & 255, scale, gain
    yield full, 0, int("80" * 20, 16), MAX, MAX
    yield full, 0xf2f2f2f2, int("80" * 20, 16), MAX, MAX
    # A reset cancels the partial row, including an asserted final beat.
    yield valid | first | 1, 0x80808080, 0x80808080, 0, 0
    yield reset | valid | last, 0, 0, 0, 0
    rng = random.Random(814)
    for mode in (0, 2, 1):
        for length in (1, 2, 3, 9) * 12:
            for i in range(length):
                if rng.randrange(4) == 0:
                    yield first | last, 123, 456, -45, -67
                flags = valid | mode | (first if i == 0 else 0) | (last if i+1 == length else 0)
                yield (flags, rng.getrandbits(32), rng.getrandbits(160),
                       rng.randrange(-2**24, 2**24), rng.randrange(-ONE, ONE))
    yield 0, 0, 0, 0, 0


def stream_cases():
    total = dot = value = 0
    for flags, word, bus, scale, gain in beats():
        if flags & 32:
            total = dot = value = 0
        elif flags & 16:
            if flags & 8:
                total = 0
            weights = coefficients(word, flags & 3)
            total += sum(w * signed(bus >> (8*i), 8) for i, w in enumerate(weights))
            if flags & 4:
                dot = signed(total, 32)
                value = sat(rne(dot * sat(rne(scale * gain, ONE)), 256))
        yield flags, word, bus, scale, gain, dot, value


def scalar_cases(folder):
    for a, b in [(MIN, 7), (MAX, -19), (17, 3), (-7, 2), (5, 2), (4, 4)]:
        yield 0, a, b, sat(a+b)
        yield 1, a, b, sat(a-b)
        yield 2, a, b, sat(rne(a*b, ONE))
        yield 3, abs(a), b, max(abs(a), abs(b))
        yield 4, a, b, a+b
        yield 5, a, b, a*b
        yield 6, a, abs(b), rne(a, abs(b))
        yield 7, a*a, 0, math.isqrt(a*a)
        yield 8, a*b, 0, sat(a*b)
        yield 14, a, 0, max(0, a)
        yield 15, a & 15, 384, sat(rne(signed(a, 4)*384, 256))
        yield 16, a, b, int(a > b)
    for peak in [0, 1, 7, 127, 128, 10239, ONE, MAX]:
        half = struct.pack("<e", peak / (127*ONE))
        bits = int.from_bytes(half, "little")
        yield 9, peak, 0, bits
        for code in (-127, 0, 127):
            yield 10, code, bits, sat(round(code * struct.unpack("<e", half)[0] * ONE))
    for op, name, lo, hi, fn in [
        (11, "sigmoid", -16, 16, lambda x: 1 / (1 + math.exp(-x))),
        (12, "tanh", -16, 16, math.tanh),
        (13, "exp", -1, 0, math.exp),
    ]:
        table = [round(fn(i / 128) * ONE) for i in range(lo*128, hi*128+1)]
        (folder / f"{name}.hex").write_text("".join(f"{y & 0xffffffff:08x}\n" for y in table))
        for x in (MIN, -ONE, -54321, -512, -17, 0, 389, ONE, MAX):
            pos = min(hi*ONE, max(lo*ONE, x)) - lo*ONE
            idx, rem = divmod(pos, 512)
            left, right = table[idx], table[min(idx+1, len(table)-1)]
            yield op, x, 0, left + rne(rem * (right - left), 512)


def run():
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / "vectors").mkdir()
        with (work / "test.txt").open("w") as out:
            for i in range(256):
                code = sum((x & 3) << (2*k) for k, x in enumerate(trits(i)))
                print(f"{code:x}", file=out)
            for rows in (list(stream_cases()), list(scalar_cases(work / "vectors"))):
                print(len(rows), file=out)
                for row in rows:
                    print(*(f"{x % 2**64:x}" if x < 0 else f"{x:x}" for x in row), file=out)
        sources = ["trit_decode.sv", "stream.sv", "special.sv", "block_tile.sv", "tb.sv"]
        subprocess.run(["iverilog", "-g2012", "-s", "tb", "-o", work / "sim", *sources],
                       cwd=HERE, check=True)
        subprocess.run(["vvp", "sim"], cwd=work, check=True)


if __name__ == "__main__":
    run()
