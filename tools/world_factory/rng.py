"""Deterministic, keyed randomness that a C# port can reproduce bit for bit.

Two rules make regeneration stable:
1. Every subsystem draws from its own stream, keyed by (seed, subsystem, local key). Adding a new
   subsystem, or drawing more numbers in one, never shifts the numbers another subsystem sees.
2. Only integer maths on 64-bit words (FNV-1a for keys, SplitMix64 for the stream). No floats feed
   back into the state, so the sequence is identical on every platform.

Golden vectors for the port are in docs/production/world_factory/contracts/rng_golden_vectors.json
and are checked by the tests.
"""

from __future__ import annotations

MASK64 = (1 << 64) - 1
FNV_OFFSET = 0xCBF29CE484222325
FNV_PRIME = 0x100000001B3


def fnv1a64(text: str) -> int:
    h = FNV_OFFSET
    for b in text.encode("utf-8"):
        h ^= b
        h = (h * FNV_PRIME) & MASK64
    return h


def splitmix64(state: int) -> tuple[int, int]:
    """Return (new_state, output)."""
    state = (state + 0x9E3779B97F4A7C15) & MASK64
    z = state
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK64
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK64
    z = z ^ (z >> 31)
    return state, z


def key_seed(seed: int, *keys: object) -> int:
    return fnv1a64(str(int(seed)) + "|" + "/".join(str(k) for k in keys))


class Stream:
    """A named random stream. Stream(seed, 'settlements', 'S03') is independent of every other key."""

    def __init__(self, seed: int, *keys: object):
        self.state = key_seed(seed, *keys)

    def u64(self) -> int:
        self.state, out = splitmix64(self.state)
        return out

    def random(self) -> float:
        return (self.u64() >> 11) / float(1 << 53)

    def uniform(self, a: float, b: float) -> float:
        return a + (b - a) * self.random()

    def randint(self, a: int, b: int) -> int:
        """Inclusive. Uses rejection sampling so it is unbiased and portable."""
        span = b - a + 1
        if span <= 0:
            raise ValueError("empty range")
        limit = (MASK64 + 1) - ((MASK64 + 1) % span)
        while True:
            x = self.u64()
            if x < limit:
                return a + (x % span)

    def chance(self, p: float) -> bool:
        return self.random() < p

    def choice(self, seq):
        if not seq:
            raise ValueError("choice from empty sequence")
        return seq[self.randint(0, len(seq) - 1)]

    def weighted(self, items: list[tuple[object, float]]):
        total = sum(w for _, w in items if w > 0)
        if total <= 0:
            raise ValueError("weights sum to zero")
        r = self.random() * total
        acc = 0.0
        for item, w in items:
            if w <= 0:
                continue
            acc += w
            if r < acc:
                return item
        return [i for i, w in items if w > 0][-1]

    def shuffled(self, seq) -> list:
        out = list(seq)
        for i in range(len(out) - 1, 0, -1):
            j = self.randint(0, i)
            out[i], out[j] = out[j], out[i]
        return out


def lattice(seed: int, layer: str, x: int, y: int) -> float:
    """Hash noise at an integer lattice point, in [0, 1)."""
    _, out = splitmix64(key_seed(seed, layer, x, y))
    return (out >> 11) / float(1 << 53)


def value_noise(seed: int, layer: str, x: float, y: float, scale: float, octaves: int = 3) -> float:
    """Smooth value noise in [0, 1). Bilinear with smoothstep; octaves halve the scale."""
    total, amp, norm = 0.0, 1.0, 0.0
    s = scale
    for o in range(octaves):
        fx, fy = x / s, y / s
        ix, iy = int(fx // 1), int(fy // 1)
        tx, ty = fx - ix, fy - iy
        tx = tx * tx * (3 - 2 * tx)
        ty = ty * ty * (3 - 2 * ty)
        lname = layer + "#" + str(o)
        a = lattice(seed, lname, ix, iy)
        b = lattice(seed, lname, ix + 1, iy)
        c = lattice(seed, lname, ix, iy + 1)
        d = lattice(seed, lname, ix + 1, iy + 1)
        v = (a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty
        total += v * amp
        norm += amp
        amp *= 0.5
        s = max(1e-6, s * 0.5)
    return total / norm
