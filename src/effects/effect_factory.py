"""Prepares the combat effect animations once and creates effect objects from them."""

from typing import Callable, Dict, Tuple

import pygame
from pygame.math import Vector2

from components.animation_component import AnimationComponent
from effects.animation import AnimationClip
from effects.effect_id import EffectId
from effects.effect_images import scale_frames_to_largest
from game_objects.game_object import GameObject, RenderLayer
from resources.animation_atlas import layout_for
from resources.asset_catalog import AnimationSheetId
from settings import CombatEffectsSettings, EffectSettings

FrameSource = Callable[[AnimationSheetId], Tuple[pygame.Surface, ...]]


class EffectFactory:
    """Builds one AnimationClip per EffectId at battle start and stamps out effect GameObjects.

    Scaling sprite-sheet frames is too slow to repeat per explosion, so
    each clip is prepared once here and shared by every effect that plays
    it. Creating an effect is then cheap: a GameObject holding an
    AnimationComponent, which destroys it when the clip ends.

    ``frame_source`` is usually ``ResourceManager.get_animation_frames``;
    tests pass simple fake frames.

    Object pooling is deliberately not used. A battle spawns a few effects
    per second, far too few for allocation to matter. Should profiling show
    otherwise, a pool could be added inside ``create`` without changing callers.
    """

    def __init__(self, settings: CombatEffectsSettings, frame_source: FrameSource) -> None:
        self._settings = settings
        self._clips: Dict[EffectId, AnimationClip] = {
            effect_id: _build_clip(settings.effect(effect_id), frame_source) for effect_id in EffectId
        }

    def clip(self, effect_id: EffectId) -> AnimationClip:
        return self._clips[effect_id]

    def create(self, effect_id: EffectId, position: Vector2, direction_degrees: float = 0.0) -> GameObject:
        """A new self-destroying effect at ``position`` plus the effect's configured offset."""
        offset = self._settings.effect(effect_id).offset
        effect = GameObject(
            position=Vector2(position) + Vector2(offset.x, offset.y),
            rotation=direction_degrees,
            render_layer=RenderLayer.EFFECTS,
        )
        effect.add_component(AnimationComponent(self._clips[effect_id]))
        return effect


def _build_clip(settings: EffectSettings, frame_source: FrameSource) -> AnimationClip:
    layout = layout_for(settings.sheet)
    frames = scale_frames_to_largest(frame_source(settings.sheet), settings.size, settings.opacity)
    return AnimationClip(
        frames=tuple(frames),
        frame_duration=settings.frame_duration,
        facing_degrees=layout.facing_degrees,
        anchor=layout.anchor,
    )
