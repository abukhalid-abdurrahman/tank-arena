"""Builds Tank instances from configuration (Factory pattern)."""

from typing import Optional

from pygame.math import Vector2

from audio.audio_mixer import AudioMixer
from combat.launch import ProjectileLauncher
from components.destructible_component import DestroyedListener
from effects.effect_factory import EffectFactory
from effects.effect_id import EffectId
from effects.effect_images import make_shield_ring, make_track_stamp, scale_frames_to_largest
from effects.ground_decals import GroundDecals
from game_objects.tank import Tank, TankVisuals
from input_system.player_input import PlayerInput
from resources.asset_catalog import AnimationSheetId, SpriteId
from resources.resource_manager import ResourceManager
from settings import PlayerSettings, TankSettings

TRACK_SPRITE = SpriteId.TANK_TRACK
DUST_SHEET = AnimationSheetId.SMOKE_CLOUD


class TankFactory:
    """Creates the tanks of one battle.

    The factory is the only place that knows the settings format and the
    ResourceManager; Tank itself receives plain values and Surfaces, so it
    can be built in tests without config files or assets.

    Effect images (track imprint, dust frames, shield ring) are derived from cached
    sprites *once* in the constructor and shared by every tank it builds:
    cutting and scaling sprite sheets is far too slow to repeat per tank or
    per frame.
    """

    def __init__(
        self,
        settings: TankSettings,
        resources: ResourceManager,
        ground: GroundDecals,
        effects: EffectFactory,
        launcher: ProjectileLauncher,
        audio: AudioMixer,
        on_destroyed: Optional[DestroyedListener] = None,
    ) -> None:
        self._settings = settings
        self._resources = resources
        self._ground = ground
        self._launcher = launcher
        self._audio = audio
        self._on_destroyed = on_destroyed
        self._muzzle_flash = effects.clip(EffectId.MUZZLE_FLASH)
        track_marks, dust = settings.track_marks, settings.dust
        self._track_stamp = make_track_stamp(
            resources.get_image(TRACK_SPRITE), track_marks.width, track_marks.spacing, track_marks.opacity
        )
        self._shield_ring = make_shield_ring(settings.shield_indicator_radius)
        self._dust_frames = tuple(
            scale_frames_to_largest(resources.get_animation_frames(DUST_SHEET), dust.size, dust.opacity)
        )

    def create(
        self, player: PlayerSettings, player_input: PlayerInput, position: Vector2, direction_degrees: float
    ) -> Tank:
        """Create one player's tank at its spawn point (from the level), driven by that player's input."""
        visuals = TankVisuals(
            sprite=self._resources.get_image(player.tank_sprite),
            track_stamp=self._track_stamp,
            dust_frames=self._dust_frames,
            muzzle_flash=self._muzzle_flash,
            shield_ring=self._shield_ring,
        )
        return Tank(
            player_id=player.player_id,
            position=(position.x, position.y),
            direction_degrees=direction_degrees,
            settings=self._settings,
            visuals=visuals,
            player_input=player_input,
            audio=self._audio,
            ground=self._ground,
            launcher=self._launcher,
            on_destroyed=self._on_destroyed,
        )
