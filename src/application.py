"""The one switch that decides whether the game keeps running."""


class ApplicationLifetime:
    """Owns "should the game loop keep going?", so quitting has exactly one path.

    Closing the window and choosing Exit in a menu both end up here. The
    game loop checks ``is_running`` once per frame and, when it turns
    False, finishes the frame and shuts down in order (scene cleanup,
    assets released, pygame closed). No menu button ever calls
    ``pygame.quit()`` or ``sys.exit()`` itself, which would skip that cleanup
    in the middle of a frame.
    """

    def __init__(self) -> None:
        self._running = True

    @property
    def is_running(self) -> bool:
        return self._running

    def request_quit(self) -> None:
        self._running = False
