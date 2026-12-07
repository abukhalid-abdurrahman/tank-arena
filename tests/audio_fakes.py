"""A fake pygame mixer: records what would be heard, needs no audio device."""

from pathlib import Path

from audio.audio_mixer import AudioMixer
from settings import AudioSettings


class FakeChannel:
    def __init__(self, index):
        self.index = index
        self.sound = None
        self.loops = None
        self.volume = 1.0
        self.state = "idle"

    def play(self, sound, loops=0):
        self.sound, self.loops, self.state = sound, loops, "playing"

    def set_volume(self, volume):
        self.volume = volume

    def pause(self):
        self.state = "paused"

    def unpause(self):
        self.state = "playing"

    def stop(self):
        self.state = "stopped"


class FakeMusic:
    def __init__(self):
        self.calls = []
        self.volume = 1.0

    def load(self, path):
        self.calls.append(("load", path))
        self.volume = 1.0  # like pygame: loading resets the music volume

    def play(self, loops=0, start=0.0, fade_ms=0):
        self.calls.append(("play", loops, fade_ms))

    def set_volume(self, volume):
        self.volume = volume

    def fadeout(self, milliseconds):
        self.calls.append(("fadeout", milliseconds))

    def stop(self):
        self.calls.append(("stop",))


class FakeMixerBackend:
    """Stands in for the ``pygame.mixer`` module with a fixed number of channels."""

    def __init__(self, free_channels=16):
        self.music = FakeMusic()
        self.channel_count = None
        self.channels = []
        self._free = free_channels

    def set_num_channels(self, count):
        self.channel_count = count

    def pause(self):
        for channel in self.playing():
            channel.pause()

    def unpause(self):
        # Like pygame.mixer.unpause: resumes every paused channel, whoever paused it.
        for channel in self.channels:
            if channel.state == "paused":
                channel.unpause()

    def find_channel(self):
        busy = [channel for channel in self.channels if channel.state in ("playing", "paused")]
        if len(busy) >= self._free:
            return None
        channel = FakeChannel(len(self.channels))
        self.channels.append(channel)
        return channel

    def playing(self):
        return [channel for channel in self.channels if channel.state == "playing"]


class FakeSounds:
    """Each sound id gets one stand-in "sound" (its id) and loads are counted."""

    def __init__(self):
        self.loads = []

    def get_sound(self, sound_id):
        self.loads.append(sound_id)
        return sound_id


def music_path(music_id):
    return Path("music") / music_id.name


def make_mixer(enabled=True, free_channels=16, **settings):
    backend = FakeMixerBackend(free_channels)
    mixer = AudioMixer(AudioSettings(**settings), FakeSounds(), music_path, enabled=enabled, backend=backend)
    return mixer, backend
