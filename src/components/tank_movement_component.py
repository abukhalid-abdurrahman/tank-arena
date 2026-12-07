"""Turns a player's logical MOVE / ROTATE input into a tank's velocity, with inertia."""

from typing import Optional

from components.component import Component
from components.rigid_body_component import RigidBodyComponent
from input_system.actions import InputAction
from input_system.player_input import PlayerInput
from math_utils import move_towards, sign
from settings import TankMovementSettings
from status.status_effect import Stat, StatSource


class TankMovementComponent(Component):
    """The tank's "driver": decides how fast the tank *wants* to go and turn.

    Responsibilities are split so that each piece stays simple:

    * input: read as normalized axes from ``PlayerInput`` (no devices here),
    * this component: turns axes into a forward speed and an angular
      velocity, with acceleration limits that make the tank feel heavy,
    * PhysicsSystem: moves the transform by that velocity and resolves
      collisions and world edges (none of that here).

    Inertia model: speeds never jump. Each fixed step they move toward a
    target by at most ``rate * step`` (see ``move_towards``). Which rate
    applies depends on the situation:

    =====================================  ======================================
    situation                              rate
    =====================================  ======================================
    input in the direction of motion       forward/reverse acceleration
    input against the direction of motion  brake deceleration, down to 0 first
    no input                               coast deceleration (rolling resistance)
    =====================================  ======================================

    Braking always targets exactly 0, so going from forward to reverse
    passes through a full stop. Rotation follows the same rules with its
    own rates.

    The tank's current speed is read back from the rigid body each step
    (velocity projected on the facing direction). If a collision stopped
    the tank, the driver sees it and does not keep a "phantom" speed. Any
    sideways velocity (e.g. from being shoved) is dropped, because tracks
    roll forward and backward, not sideways.

    Speed boosts: top speeds and accelerations are the configured values
    times ``stats.multiplier(MOVEMENT_SPEED)``, recalculated every step.
    The configuration is never changed, so when a boost ends the tank is
    simply above its normal top speed and coasts back down to it.

    ``enabled = False`` takes the driver's hands off the controls: input is
    ignored and the tank coasts to a stop under the normal inertia rules,
    instead of freezing in place (used when a round is over).
    """

    def __init__(
        self, player_input: PlayerInput, settings: TankMovementSettings, stats: Optional[StatSource] = None
    ) -> None:
        super().__init__()
        self._player_input = player_input
        self._settings = settings
        self._stats = stats
        self._body: Optional[RigidBodyComponent] = None
        self.enabled = True

    @property
    def forward_speed(self) -> float:
        """Signed speed along the facing direction: positive forward, negative in reverse."""
        return self._require_body().velocity.dot(self.game_object.transform.forward)

    def fixed_update(self, step: float) -> None:
        body = self._require_body()
        move_input = self._player_input.get_axis(InputAction.MOVE) if self.enabled else 0.0
        rotate_input = self._player_input.get_axis(InputAction.ROTATE) if self.enabled else 0.0

        speed = self._next_speed(self.forward_speed, move_input, step, self.speed_multiplier)
        body.velocity = self.game_object.transform.forward * speed
        body.angular_velocity = self._next_angular_velocity(body.angular_velocity, rotate_input, step)

    @property
    def speed_multiplier(self) -> float:
        """How much status effects currently scale top speeds and acceleration (1.0 = normal)."""
        return self._stats.multiplier(Stat.MOVEMENT_SPEED) if self._stats is not None else 1.0

    def _next_speed(self, speed: float, move_input: float, step: float, multiplier: float) -> float:
        settings = self._settings
        if move_input == 0:
            return move_towards(speed, 0.0, settings.coast_deceleration * step)
        if sign(speed) == -sign(move_input):
            # Reversing direction: brake to a full stop before accelerating the other way.
            return move_towards(speed, 0.0, settings.brake_deceleration * step)

        if move_input > 0:
            target, acceleration = move_input * settings.max_forward_speed, settings.forward_acceleration
        else:
            target, acceleration = move_input * settings.max_reverse_speed, settings.reverse_acceleration
        target, acceleration = target * multiplier, acceleration * multiplier
        # Partial stick input lowers the target speed. If the tank is going
        # faster than that, it slows down at the rolling rate rather than braking hard.
        rate = acceleration if abs(target) > abs(speed) else settings.coast_deceleration
        return move_towards(speed, target, rate * step)

    def _next_angular_velocity(self, angular_velocity: float, rotate_input: float, step: float) -> float:
        settings = self._settings
        target = rotate_input * settings.max_angular_velocity
        speeding_up_same_way = sign(target) == sign(angular_velocity) and abs(target) > abs(angular_velocity)
        starting_to_turn = angular_velocity == 0 and target != 0
        if speeding_up_same_way or starting_to_turn:
            return move_towards(angular_velocity, target, settings.angular_acceleration * step)
        if sign(target) == -sign(angular_velocity):
            # Reversing the turn: spin down to 0 first.
            return move_towards(angular_velocity, 0.0, settings.angular_deceleration * step)
        return move_towards(angular_velocity, target, settings.angular_deceleration * step)

    def _require_body(self) -> RigidBodyComponent:
        # Looked up on first use rather than in on_attach, so the tank can add
        # its components in any order.
        if self._body is None:
            self._body = self.game_object.get_component(RigidBodyComponent)
        return self._body
