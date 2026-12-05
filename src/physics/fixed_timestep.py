"""Fixed-timestep accumulator: turns variable frame times into a whole number of equal physics steps."""


class FixedTimestep:
    """Decides how many fixed physics steps to run for each rendered frame.

    Physics with a variable ``dt`` behaves differently on fast and slow
    machines: a long frame lets a tank move far enough to tunnel into
    another one. So real frame time is accumulated and drained in equal
    ``step`` slices. Leftover time carries into the next frame, so no
    time is lost.

    ``max_substeps`` caps the work per frame. Without it, one long stall
    would demand so many steps that the next frame is even slower (the
    "spiral of death"). Time beyond the cap is dropped: the game briefly
    runs slower instead of freezing.
    """

    def __init__(self, step: float, max_substeps: int) -> None:
        self._step = step
        self._max_substeps = max_substeps
        self._accumulated = 0.0

    @property
    def step(self) -> float:
        return self._step

    def advance(self, frame_time: float) -> int:
        """Add ``frame_time`` seconds and return how many steps to run now."""
        self._accumulated += frame_time
        steps = min(int(self._accumulated / self._step), self._max_substeps)
        self._accumulated -= steps * self._step
        if steps == self._max_substeps:
            # Drop the backlog we refused to simulate (keep at most one partial step).
            self._accumulated = min(self._accumulated, self._step)
        return steps
