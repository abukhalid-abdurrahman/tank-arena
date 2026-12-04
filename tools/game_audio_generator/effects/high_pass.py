from dataclasses import dataclass

import numpy as np

from synthesis import filters


@dataclass(frozen=True)
class HighPass:
    cutoff: float = 40.0
    order: int = 2

    def process(self, x: np.ndarray, sample_rate: int) -> np.ndarray:
        return filters.high_pass(x, sample_rate, self.cutoff, self.order)
