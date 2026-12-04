from dataclasses import dataclass

import numpy as np

from synthesis import spatial


@dataclass(frozen=True)
class Reverb:
    decay: float = 0.6
    mix: float = 0.2
    seed: int = 0

    def process(self, x: np.ndarray, sample_rate: int) -> np.ndarray:
        return spatial.reverb(x, sample_rate, self.decay, self.mix, np.random.default_rng(self.seed))
