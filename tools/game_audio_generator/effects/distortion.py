from dataclasses import dataclass

import numpy as np

from synthesis import dynamics


@dataclass(frozen=True)
class Distortion:
    drive: float = 2.0

    def process(self, x: np.ndarray, sample_rate: int) -> np.ndarray:
        return dynamics.saturate(x, self.drive)
