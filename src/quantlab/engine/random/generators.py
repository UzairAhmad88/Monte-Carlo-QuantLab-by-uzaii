"""Reproducible PCG64 random-number generation and stream management (Phase 3, Step 3.4).

Notes:
- Built exclusively on NumPy's modern ``Generator(PCG64(...))`` and ``SeedSequence``.
- **Not cryptographic:** suitable for quantitative simulation, not security tokens.
- Never uses global RNG state (``np.random.seed`` or module-level ``np.random.*``).
- Exact bitwise reproducibility depends on NumPy version, BitGenerator (``PCG64``),
  platform, and sampling order.
"""

from __future__ import annotations

import hashlib
from typing import Any

import numpy as np
from numpy.random import PCG64, Generator, SeedSequence


def _validate_root_seed(seed: int | SeedSequence | None) -> int | SeedSequence | None:
    if seed is None or isinstance(seed, SeedSequence):
        return seed
    if isinstance(seed, bool) or not isinstance(seed, (int, np.integer)):
        raise TypeError(f"seed must be a non-negative integer or SeedSequence, got {type(seed).__name__}.")
    seed_int = int(seed)
    if seed_int < 0:
        raise ValueError(f"seed must be non-negative (>= 0), got {seed_int}.")
    return seed_int


def create_rng(seed: int | SeedSequence | None = None) -> Generator:
    """Create a ``Generator(PCG64(seed))`` instance from an explicit seed or ``SeedSequence``."""
    return Generator(PCG64(_validate_root_seed(seed)))


def validate_rng(rng: Any) -> Generator:
    """Ensure caller supplied an explicit ``numpy.random.Generator`` instance."""
    if not isinstance(rng, Generator):
        raise TypeError(f"rng must be an explicit numpy.random.Generator, got {type(rng).__name__}.")
    return rng


def validate_sample_size(size: Any) -> int | tuple[int, ...] | None:
    """Validate ``size`` strictly (rejects booleans, floats, and negative dimensions)."""
    if size is None:
        return None
    if isinstance(size, bool):
        raise TypeError("size must be an int, tuple of ints, or None, not bool.")
    if isinstance(size, (int, np.integer)):
        n = int(size)
        if n < 0:
            raise ValueError(f"size must be non-negative (>= 0), got {n}.")
        return n
    if isinstance(size, tuple):
        dims: list[int] = []
        for item in size:
            if isinstance(item, bool) or not isinstance(item, (int, np.integer)):
                raise TypeError(f"size tuple entries must be strict ints, got {type(item).__name__}.")
            d = int(item)
            if d < 0:
                raise ValueError(f"size tuple dimensions must be non-negative (>= 0), got {d}.")
            dims.append(d)
        return tuple(dims)
    raise TypeError(f"size must be an int, tuple of ints, or None, got {type(size).__name__}.")


def spawn_rngs(root_seed: int | SeedSequence, count: int) -> tuple[Generator, ...]:
    """Derive ``count`` independent child ``PCG64`` generators via ``SeedSequence.spawn``."""
    if isinstance(count, bool) or not isinstance(count, (int, np.integer)):
        raise TypeError(f"count must be a positive integer, got {type(count).__name__}.")
    c = int(count)
    if c <= 0:
        raise ValueError(f"count must be strictly positive (>= 1), got {c}.")
    if root_seed is None:
        raise ValueError("root_seed must be explicit (not None) to spawn deterministic streams.")
    validated = _validate_root_seed(root_seed)
    seq = validated if isinstance(validated, SeedSequence) else SeedSequence(validated)
    return tuple(Generator(PCG64(child)) for child in seq.spawn(c))


def derive_named_rng(root_seed: int, name: str) -> Generator:
    """Derive a deterministic, order-independent named child stream using SHA-256.

    Avoids Python's process-randomized built-in ``hash()``. Adding an unrelated
    named stream never changes the identity or sequence of existing streams.
    """
    if root_seed is None or isinstance(root_seed, bool) or not isinstance(root_seed, (int, np.integer)):
        raise TypeError("root_seed must be an explicit non-negative integer.")
    seed_int = int(root_seed)
    if seed_int < 0:
        raise ValueError(f"root_seed must be non-negative (>= 0), got {seed_int}.")
    if not isinstance(name, str) or not name.strip():
        raise ValueError("stream name must be a non-empty, non-whitespace string.")
    digest = hashlib.sha256(name.strip().encode("utf-8")).digest()
    stream_id = int.from_bytes(digest[:16], byteorder="big", signed=False)
    seq = SeedSequence(entropy=(seed_int, stream_id))
    return Generator(PCG64(seq))


def standard_normal(n_samples: int, rng: Generator) -> np.ndarray:
    """Draw ``n_samples`` standard normal variates from an explicit ``Generator``."""
    gen = validate_rng(rng)
    if isinstance(n_samples, bool) or not isinstance(n_samples, (int, np.integer)) or int(n_samples) <= 0:
        raise ValueError("n_samples must be positive")
    return gen.standard_normal(int(n_samples))
