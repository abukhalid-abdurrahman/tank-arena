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

# Player identity: the tank colors, used wherever the UI names a player.
PLAYER_COLORS: Tuple[Color, ...] = ((80, 150, 255), (240, 80, 64))

# HUD and menus share one palette: dark translucent plates, light text, and
# the yellow of the hazard stripes on the menu art for whatever is selected.
UI_PANEL_FILL: Color = (16, 18, 24)
UI_PANEL_ALPHA = 190
UI_PANEL_BORDER: Color = (70, 74, 82)
UI_TEXT: Color = (235, 235, 235)
UI_TEXT_MUTED: Color = (150, 150, 150)
UI_HIGHLIGHT: Color = (250, 200, 60)
UI_WARNING: Color = (240, 80, 64)
BUTTON_FILL: Color = (40, 42, 48)
BUTTON_SELECTED_FILL: Color = (72, 64, 32)

# Darkens the frozen game behind the pause menu.
DIM_ALPHA = 150
