"""Run the learned Boolean recurrence and compare every transition to Icarus."""
import random
import string
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ALPHABET = " " + string.ascii_lowercase + ".,?!'"


def read_words(name, count, width):
    words = [int(line, 16) for line in (HERE / name).read_text().splitlines()]
    if len(words) != count or any(w < 0 or w >= 1 << width for w in words):
        raise ValueError(f"invalid shape for {name}")
    return words


CODES = read_words("code.hex", 32, 64)
MEMORY = read_words("next_state.hex", 192, 20)
VOTES = read_words("vote.hex", 384, 20)


def bank(inputs, gates):
    output = 0
    for bit, word in enumerate(gates):
        a = (inputs >> (word >> 12)) & 1
        b = (inputs >> ((word >> 4) & 255)) & 1
        output |= ((word >> (2 * a + b)) & 1) << bit
    return output


def step(state, symbol):
    code = CODES[symbol]
    state = bank(state << 64 | code, MEMORY)
    votes = bank(state << 64 | code, VOTES)
    scores = [bin((votes >> (12 * i)) & 4095).count("1") for i in range(32)]
    return state, scores.index(max(scores))


def vectors():
    rng = random.Random(934)
    state = 0
    for cycle in range(1024):
        symbol = cycle if cycle < 32 else rng.randrange(32)
        reset, enable = int(cycle in (121, 512)), int(cycle % 7 != 0)
        candidate, prediction = step(state, symbol)
        if reset:
            state = 0
        elif enable:
            state = candidate
        yield f"{reset:x}{enable:x}{symbol:02x}{prediction:02x}{state:048x}"


def check():
    with tempfile.TemporaryDirectory() as tmp:
        sim = Path(tmp) / "sim"
        data = Path(tmp) / "vectors.hex"
        data.write_text("\n".join(vectors()) + "\n")
        subprocess.run(["iverilog", "-g2012", "-s", "tb", "-o", sim,
                        "student.v", "tb.sv"], cwd=HERE, check=True)
        subprocess.run(["vvp", sim, f"+data={data}"], cwd=HERE, check=True)


if __name__ == "__main__":
    check()
    state = 0
    text = "the shop "
    for c in text:
        state, token = step(state, ALPHABET.index(c))
    for _ in range(40):
        text += ALPHABET[token]
        state, token = step(state, token)
    print("Greedy continuation", repr(text))
