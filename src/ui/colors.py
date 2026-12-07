"""Named RGB colors used across scenes."""

from typing import Tuple

Color = Tuple[int, int, int]

BLACK: Color = (0, 0, 0)
WHITE: Color = (255, 255, 255)

# Health bar: a dark track, a green fill that turns red when health runs low.
HEALTH_BAR_BACKGROUND: Color = (24, 24, 32)
HEALTH_BAR_BORDER: Color = (0, 0, 0)
HEALTH_BAR_FILL: Color = (72, 200, 72)
HEALTH_BAR_LOW_FILL: Color = (220, 56, 48)

# Shield bonus: a translucent blue bubble with a brighter rim around the tank.
SHIELD_FILL: Color = (90, 170, 255)
SHIELD_RIM: Color = (170, 220, 255)
