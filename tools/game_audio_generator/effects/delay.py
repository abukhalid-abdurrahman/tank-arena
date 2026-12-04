from dataclasses import dataclass

import numpy as np

from synthesis import spatial


@dataclass(frozen=True)
class Delay:
    time: float = 0.2
    feedback: float = 0.4
    mix: float = 0.3

    def process(self, x: np.ndarray, sample_rate: int) -> np.ndarray:
        return spatial.echo(x, sample_rate, self.time, self.feedback, self.mix)
