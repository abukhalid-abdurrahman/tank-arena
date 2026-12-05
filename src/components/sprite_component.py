"""Draws a GameObject's image using its transform."""

from typing import Optional, Tuple

import pygame

from components.component import Component

TransformKey = Tuple[float, float, float]


class SpriteComponent(Component):
    """Renders one image centered on the owner's position, scaled and rotated by its transform.

    The image is the *shared* Surface from the ResourceManager. Two tanks
    using the same sprite reference one image in memory. This component never
    modifies it and only produces a transformed copy for drawing.
    """

    def __init__(self, image: pygame.Surface) -> None:
        super().__init__()
        self._image = image
        self._transformed_image: Optional[pygame.Surface] = None
        self._transformed_for: Optional[TransformKey] = None

    @property
    def image(self) -> pygame.Surface:
        return self._image

    def render(self, surface: pygame.Surface) -> None:
        transform = self.game_object.transform
        image = self._image_for(transform.rotation, transform.scale.x, transform.scale.y)
        # Rotating grows the image's bounding box (a rotated square needs a
        # bigger rectangle). Placing the *center* of that box on the position
        # makes the sprite turn around its center, not its top-left corner.
        surface.blit(image, image.get_rect(center=(round(transform.position.x), round(transform.position.y))))

    def on_destroy(self) -> None:
        self._transformed_image = None
        self._transformed_for = None

    def _image_for(self, rotation: float, scale_x: float, scale_y: float) -> pygame.Surface:
        """Return the scaled-and-rotated image, rebuilding it only when the transform changed.

        Scaling and rotating are the expensive part of drawing a sprite. A
        stationary tank keeps the same transform frame after frame, so
        caching the last result turns that cost into a comparison of three
        numbers.
        """
        key = (rotation, scale_x, scale_y)
        if key != self._transformed_for or self._transformed_image is None:
            self._transformed_image = _scale_then_rotate(self._image, rotation, scale_x, scale_y)
            self._transformed_for = key
        return self._transformed_image


def _scale_then_rotate(image: pygame.Surface, rotation: float, scale_x: float, scale_y: float) -> pygame.Surface:
    # Scale first, then rotate: scaling an axis-aligned image keeps "x" and
    # "y" meaning the sprite's own width and height. Scaling after rotation
    # would stretch along the screen's axes and skew a turned sprite.
    width, height = image.get_size()
    target_size = (max(1, round(width * scale_x)), max(1, round(height * scale_y)))
    scaled = image if target_size == (width, height) else pygame.transform.smoothscale(image, target_size)
    # pygame rotates counter-clockwise for positive angles; our convention is clockwise.
    return pygame.transform.rotate(scaled, -rotation) if rotation else scaled
