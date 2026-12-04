from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

import numpy as np


class Effect(Protocol):
    def process(self, x: np.ndarray, sample_rate: int) -> np.ndarray:
        """Return processed audio with the same shape."""


def apply_chain(x: np.ndarray, sample_rate: int, chain: Sequence[Effect]) -> np.ndarray:
    for effect in chain:
        x = effect.process(x, sample_rate)
    return x


def apply_chain_periodic(x: np.ndarray, sample_rate: int, chain: Sequence[Effect]) -> np.ndarray:
    """Process a loop so that tails continue across the seam.

    The chain runs on enough repetitions to reach a steady state, and the last one is kept.
    """
    if not chain:
        return x
    copies = 1 + max(1, int(np.ceil(3.0 * sample_rate / len(x))))
    tiled = np.concatenate([x] * copies)
    return apply_chain(tiled, sample_rate, chain)[-len(x):]
