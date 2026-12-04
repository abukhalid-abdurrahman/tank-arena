from dataclasses import dataclass

import numpy as np

from synthesis import filters


@dataclass(frozen=True)
class LowPass:
    cutoff: float = 8000.0
    order: int = 2

    def process(self, x: np.ndarray, sample_rate: int) -> np.ndarray:
        return filters.low_pass(x, sample_rate, self.cutoff, self.order)
