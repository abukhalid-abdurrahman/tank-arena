"""Identifiers of the scenes the game can switch to."""

from enum import IntEnum


class SceneId(IntEnum):
    """Scenes registered in the SceneManager.

    IntEnum keeps the agreed numeric ids (0, 1) while code always uses the
    readable name. The loading screen is intentionally absent: it runs once
    as the initial scene and is never a transition target.
    """

    MAIN_MENU = 0
    BATTLE = 1
