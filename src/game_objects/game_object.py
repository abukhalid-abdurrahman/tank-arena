"""Base class of every entity that exists in a scene."""

from enum import Enum, IntEnum, auto
from typing import TYPE_CHECKING, ClassVar, Dict, Optional, Type, TypeVar

import pygame

import strings
from components.component import Component
from components.transform_component import TransformComponent, VectorLike

if TYPE_CHECKING:
    from physics.collision_event import CollisionEvent

ComponentType = TypeVar("ComponentType", bound=Component)


class GameObjectState(Enum):
    """Lifecycle state. A single enum instead of several flags such as ``is_active`` and ``is_destroyed``."""

    ACTIVE = auto()  # updated and rendered
    INACTIVE = auto()  # still exists, but skipped (e.g. a bonus waiting to respawn)
    DESTROYED = auto()  # final; the owning collection removes it


class RenderLayer(IntEnum):
    """Drawing order between kinds of objects: lower layers are drawn first (underneath).

    The full frame, bottom to top::

        ground texture       drawn by the Arena (one cached surface)
        ground decals        drawn by the scene (track marks baked into one surface)
        GROUND_DECORATIONS   objects lying flat on the ground
        WORLD                walls, obstacles, tanks and shells, Y-sorted together
        EFFECTS              explosions, smoke, sparks
        overlay              health bars (``render_overlay``), then the scene's UI

    Static environment and dynamic objects deliberately share one layer.
    With a separate "static" layer underneath, a tank driving north of a
    wall would be drawn *over* it. Sorted together by how far down the
    screen each one stands, the wall in front hides the tank behind it.
    """

    GROUND_DECORATIONS = 0  # bonuses lie on the ground, under the tanks that drive over them
    WORLD = 1  # walls, obstacles, tanks, shells: ordered by depth (see game_objects.draw_order)
    EFFECTS = 2  # effects play above whatever caused them


class GameObject:
    """A container and lifecycle owner for components.

    A GameObject has no gameplay behavior of its own. What it *can do*
    depends on which components it holds. Its job is to:

    * attach components and let code look them up by type,
    * run their lifecycle hooks in a predictable order (insertion order,
      so the transform, added first, is always processed first),
    * track whether the object is active, inactive or destroyed.

    Every object gets a TransformComponent automatically, because anything
    that exists in a scene has a place in it.

    Components are stored by their exact class, one per class. That keeps
    lookups O(1) and unambiguous (``get_component(SpriteComponent)``).

    ``default_render_layer`` is a class-level declaration: a subclass states
    where its objects are drawn instead of every scene managing drawing
    order by hand. A single object can override it (``render_layer=``),
    which is how a plain effect GameObject lands on the EFFECTS layer.
    """

    default_render_layer: ClassVar[RenderLayer] = RenderLayer.WORLD

    def __init__(
        self,
        position: VectorLike = (0.0, 0.0),
        rotation: float = 0.0,
        scale: VectorLike = (1.0, 1.0),
        render_layer: Optional[RenderLayer] = None,
    ) -> None:
        self._render_layer = self.default_render_layer if render_layer is None else render_layer
        self._components: Dict[Type[Component], Component] = {}
        self._state = GameObjectState.ACTIVE
        self._transform = self.add_component(TransformComponent(position, rotation, scale))

    # --- Components ---------------------------------------------------------

    @property
    def transform(self) -> TransformComponent:
        """Shortcut to the always-present transform."""
        return self._transform

    def add_component(self, component: ComponentType) -> ComponentType:
        """Attach ``component`` and return it, so callers can keep a typed reference."""
        component_type = type(component)
        if self._state is GameObjectState.DESTROYED:
            raise RuntimeError(
                strings.COMPONENT_ADDED_TO_DESTROYED.format(component=component_type.__name__, game_object=self)
            )
        if component_type in self._components:
            raise ValueError(
                strings.COMPONENT_DUPLICATE.format(game_object=self, component_type=component_type.__name__)
            )
        self._components[component_type] = component
        component.attach(self)
        return component

    def get_component(self, component_type: Type[ComponentType]) -> ComponentType:
        """Return the attached component of exactly ``component_type``."""
        component = self._components.get(component_type)
        if component is None:
            raise LookupError(
                strings.COMPONENT_NOT_FOUND.format(game_object=self, component_type=component_type.__name__)
            )
        return component  # type: ignore[return-value]  # the dict key guarantees the type

    def has_component(self, component_type: Type[Component]) -> bool:
        return component_type in self._components

    @property
    def render_layer(self) -> RenderLayer:
        return self._render_layer

    # --- Lifecycle state ----------------------------------------------------

    @property
    def state(self) -> GameObjectState:
        return self._state

    @property
    def is_active(self) -> bool:
        return self._state is GameObjectState.ACTIVE

    @property
    def is_destroyed(self) -> bool:
        return self._state is GameObjectState.DESTROYED

    def set_active(self, active: bool) -> None:
        """Pause or resume the object. A destroyed object stays destroyed."""
        if self._state is GameObjectState.DESTROYED or self.is_active == active:
            return
        self._state = GameObjectState.ACTIVE if active else GameObjectState.INACTIVE
        for component in tuple(self._components.values()):
            component.on_active_changed(active)

    def destroy(self) -> None:
        """Mark the object destroyed and let components clean up.

        The object is not removed here: whoever owns the collection of
        objects removes destroyed ones at a safe point (after the update
        loop), so nobody's iteration is disturbed. Calling destroy twice is
        harmless.
        """
        if self._state is GameObjectState.DESTROYED:
            return
        self._state = GameObjectState.DESTROYED
        # Reverse order: components added later may depend on earlier ones
        # (everything depends on the transform), so they are cleaned up first.
        for component in reversed(tuple(self._components.values())):
            component.on_destroy()

    # --- Frame hooks --------------------------------------------------------

    def fixed_update(self, step: float) -> None:
        if not self.is_active:
            return
        for component in tuple(self._components.values()):
            component.fixed_update(step)

    def handle_collision(self, collision: "CollisionEvent") -> None:
        """Forward a collision to every component; stops early if a component destroys the object."""
        for component in tuple(self._components.values()):
            if not self.is_active:
                return
            component.on_collision(collision)

    def update(self, delta_time: float) -> None:
        if not self.is_active:
            return
        for component in tuple(self._components.values()):
            component.update(delta_time)

    def render(self, surface: pygame.Surface) -> None:
        if not self.is_active:
            return
        for component in self._components.values():
            component.render(surface)

    def render_overlay(self, surface: pygame.Surface) -> None:
        """Draw information that must stay readable above the whole world (e.g. a health bar)."""
        if not self.is_active:
            return
        for component in self._components.values():
            component.render_overlay(surface)

    def __repr__(self) -> str:
        return f"{type(self).__name__}(position={tuple(self._transform.position)}, state={self._state.name})"
