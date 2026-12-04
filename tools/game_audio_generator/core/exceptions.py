"""Explicit exception hierarchy of the project."""


class AudioGeneratorError(Exception):
    """Base class for every error raised by this project."""


class ConfigurationError(AudioGeneratorError):
    """The audio configuration is invalid."""


class ParameterError(AudioGeneratorError):
    """A sound parameter is unknown, has a wrong type, or is out of range."""


class UnknownSoundError(AudioGeneratorError):
    """No sound is registered under the requested identifier."""


class RegistrationError(AudioGeneratorError):
    """A sound generator cannot be registered."""


class AudioValidationError(AudioGeneratorError):
    """Generated audio is not safe to export."""


class ExportError(AudioGeneratorError):
    """A WAV file cannot be written or read."""
