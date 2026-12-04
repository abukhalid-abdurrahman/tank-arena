from dataclasses import dataclass

import numpy as np

from synthesis import dynamics


@dataclass(frozen=True)
class Compressor:
    threshold_db: float = -18.0
    ratio: float = 3.0
    attack: float = 0.005
    release: float = 0.08
    makeup_db: float = 0.0

    def process(self, x: np.ndarray, sample_rate: int) -> np.ndarray:
        return dynamics.compress(x, sample_rate, self.threshold_db, self.ratio,
                                 self.attack, self.release, self.makeup_db)
