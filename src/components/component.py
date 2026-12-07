"""Base class of every component."""

from typing import TYPE_CHECKING, Optional

import pygame

import strings

if TYPE_CHECKING:
    # Imported only for type hints: game_object.py imports components, so a
    # runtime import here would be circular.
    from game_objects.game_object import GameObject
    from physics.collision_event import CollisionEvent


class Component:
    """One independent capability of a GameObject (Component pattern).

    Instead of a Tank class that moves, draws, plays sounds and takes damage
    all by itself, a tank is *composed* of small components, each doing one
    job. Components are reusable: a crate can use the same SpriteComponent
    as a tank.

    Lifecycle, driven by the owning GameObject (every hook is optional):

        on_attach         -> once, right after the component is added (initialization)
        fixed_update      -> every physics step while the owner is active (simulation)
        update            -> every frame while the owner is active (effects, audio)
        render            -> every frame while the owner is active (visual components)
        render_overlay    -> every frame, after the whole world is drawn (health bars)
        on_collision      -> when the PhysicsSystem finds the owner touching another object
        on_active_changed -> when the owner is deactivated or reactivated
        on_destroy        -> once, when the owner is destroyed (cleanup)

    ``fixed_update`` and ``update`` are separate on purpose (as in Unity's
    FixedUpdate / Update). Anything that feeds the physics simulation runs
    at the fixed physics rate, so it behaves the same at 30 or 144 FPS.
    Purely visual or audio work runs once per rendered frame.

    The default hooks do nothing, so a component overrides only what it needs.
    """

    def __init__(self) -> None:
        self._game_object: Optional["GameObject"] = None

    @property
    def game_object(self) -> "GameObject":
        """The owner, so a component can reach sibling components (e.g. the transform)."""
        if self._game_object is None:
            raise RuntimeError(strings.COMPONENT_NOT_ATTACHED.format(component=type(self).__name__))
        return self._game_object

    def attach(self, game_object: "GameObject") -> None:
        """Bind the component to its owner. Called by ``GameObject.add_component``."""
        if self._game_object is not None:
            raise RuntimeError(strings.COMPONENT_ALREADY_ATTACHED.format(component=type(self).__name__))
        self._game_object = game_object
        self.on_attach()

    def on_attach(self) -> None:
        """Initialize the component once it has an owner."""

    def fixed_update(self, step: float) -> None:
        """Advance simulation-related state by one fixed physics step of ``step`` seconds."""

    def update(self, delta_time: float) -> None:
        """Advance the component by ``delta_time`` seconds (the real frame time)."""

    def render(self, surface: pygame.Surface) -> None:
        """Draw the component. Only visual components override this."""

    def render_overlay(self, surface: pygame.Surface) -> None:
        """Draw on top of every object (after all layers), so walls or effects never hide it."""

    def on_collision(self, collision: "CollisionEvent") -> None:
        """React to touching ``collision.other`` (after the physics step resolved it)."""

    def on_active_changed(self, active: bool) -> None:
        """React to the owner being paused or resumed (e.g. pause looping sounds)."""

    def on_destroy(self) -> None:
        """Release whatever the component holds when its owner is destroyed."""
