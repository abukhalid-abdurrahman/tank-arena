"""Fake devices and input system for tests: no pygame window or controller required."""

from input_system.player_input import PlayerInput

# Arbitrary fake key codes; tests resolve key names through KEY_CODES.
KEY_CODES = {name: code for code, name in enumerate(
    ["w", "a", "s", "d", "space", "up", "down", "left", "right", "return", "q", "escape", "p"], start=1
)}


def resolve_key(name):
    try:
        return KEY_CODES[name.lower()]
    except KeyError:
        raise ValueError("unknown key name") from None


class FakeKeyboard:
    """Stands in for pygame.key.get_pressed: a set of held keys addressed by key code."""

    def __init__(self):
        self.held = set()

    def press(self, *names):
        self.held.update(KEY_CODES[name] for name in names)

    def release(self, *names):
        self.held.difference_update(KEY_CODES[name] for name in names)

    def state(self):
        held = frozenset(self.held)
        return _KeyState(held)


class _KeyState:
    def __init__(self, held):
        self._held = held

    def __getitem__(self, key_code):
        return key_code in self._held


class FakeJoystick:
    """Implements the JoystickLike protocol with settable raw axes and buttons."""

    def __init__(self, instance_id, name="DualSense Wireless Controller", axis_count=6, button_count=16):
        self.instance_id = instance_id
        self.name = name
        self.axis_count = axis_count
        self.button_count = button_count
        self.raw_axes = {}
        self.held_buttons = set()
        self.released = False

    def get_instance_id(self):
        return self.instance_id

    def get_name(self):
        return self.name

    def get_numaxes(self):
        return self.axis_count

    def get_numbuttons(self):
        return self.button_count

    def get_axis(self, axis_index):
        return self.raw_axes.get(axis_index, 0.0)

    def get_button(self, button_index):
        return button_index in self.held_buttons

    def quit(self):
        self.released = True


class FakeJoystickPort:
    """Plays the role of pygame.joystick.Joystick(device_index) for plugged-in fakes."""

    def __init__(self):
        self.devices = {}

    def plug(self, device_index, joystick):
        self.devices[device_index] = joystick
        return joystick

    def open(self, device_index):
        return self.devices[device_index]


class FakeInputSystem:
    """Hands out one PlayerInput per player id, like the real InputSystem."""

    def __init__(self):
        self.players = {}

    def player(self, player_id):
        return self.players.setdefault(player_id, PlayerInput(player_id))
