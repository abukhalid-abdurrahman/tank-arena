import pytest

from application import ApplicationLifetime

from audio_fakes import make_mixer
from resources.asset_catalog import MusicId
from scenes.loading_scene import LoadingScene
from scenes.main_menu_scene import MainMenuScene
from scenes.scene import Scene
from scenes.scene_id import SceneId
from scenes.scene_manager import SceneManager, SceneNotRegisteredError


class RecordingScene(Scene):
    """Fake scene that records lifecycle calls into a shared journal."""

    def __init__(self, name, journal, next_scene=None):
        self.name = name
        self.journal = journal
        self.next_scene = next_scene

    def on_enter(self):
        self.journal.append(f"enter {self.name}")

    def on_exit(self):
        self.journal.append(f"exit {self.name}")

    def handle_event(self, event):
        self.journal.append(f"event {self.name}")

    def update(self, delta_time):
        self.journal.append(f"update {self.name}")
        return self.next_scene

    def render(self, surface):
        self.journal.append(f"render {self.name}")


def make_manager(journal, initial_next_scene=None):
    factories = {
        SceneId.MAIN_MENU: lambda: RecordingScene("menu", journal),
        SceneId.BATTLE: lambda: RecordingScene("battle", journal),
    }
    return SceneManager(factories, RecordingScene("loading", journal, initial_next_scene))


def test_scene_ids_keep_their_agreed_numbers():
    assert (SceneId.MAIN_MENU, SceneId.BATTLE) == (0, 1)


def test_initial_scene_is_entered_on_creation():
    journal = []

    make_manager(journal)

    assert journal == ["enter loading"]


def test_switch_exits_current_scene_before_entering_the_next():
    journal = []
    manager = make_manager(journal)

    manager.switch_to(SceneId.BATTLE)

    assert journal == ["enter loading", "exit loading", "enter battle"]
    assert manager.current_scene.name == "battle"


def test_scene_requests_transition_by_returning_scene_id_from_update():
    journal = []
    manager = make_manager(journal, initial_next_scene=SceneId.MAIN_MENU)

    manager.update(0.016)

    assert manager.current_scene.name == "menu"
    assert journal[-3:] == ["update loading", "exit loading", "enter menu"]


def test_scene_stays_active_while_update_returns_none():
    journal = []
    manager = make_manager(journal)

    manager.update(0.016)
    manager.update(0.016)

    assert manager.current_scene.name == "loading"


def test_each_switch_creates_a_fresh_scene_instance():
    manager = make_manager([])

    manager.switch_to(SceneId.BATTLE)
    first_battle = manager.current_scene
    manager.switch_to(SceneId.MAIN_MENU)
    manager.switch_to(SceneId.BATTLE)

    assert manager.current_scene is not first_battle


def test_events_and_rendering_go_to_the_active_scene_only():
    journal = []
    manager = make_manager(journal)
    manager.switch_to(SceneId.BATTLE)
    journal.clear()

    manager.handle_event(object())
    manager.render(object())

    assert journal == ["event battle", "render battle"]


def test_switching_to_unregistered_scene_fails_and_keeps_current_scene():
    journal = []
    manager = SceneManager({}, RecordingScene("loading", journal))

    with pytest.raises(SceneNotRegisteredError):
        manager.switch_to(SceneId.BATTLE)

    assert manager.current_scene.name == "loading"
    assert "exit loading" not in journal


# --- Scene music -----------------------------------------------------------------


class MusicScene(RecordingScene):
    def __init__(self, name, journal, music):
        super().__init__(name, journal)
        self.music = music


def test_each_scene_switch_applies_the_scenes_declared_music():
    mixer, backend = make_mixer()
    journal = []
    factories = {
        SceneId.MAIN_MENU: lambda: MusicScene("menu", journal, MusicId.BACKGROUND),
        SceneId.BATTLE: lambda: MusicScene("battle", journal, MusicId.BACKGROUND),
    }
    manager = SceneManager(factories, MusicScene("loading", journal, None), music=mixer)
    assert mixer.current_music is None

    manager.switch_to(SceneId.MAIN_MENU)
    manager.switch_to(SceneId.BATTLE)

    # Menu -> battle share the track: it was loaded once and keeps playing.
    assert [call[0] for call in backend.music.calls] == ["load", "play"]
    assert mixer.current_music is MusicId.BACKGROUND


def test_switching_to_a_silent_scene_fades_the_music_out():
    mixer, backend = make_mixer()
    journal = []
    factories = {SceneId.MAIN_MENU: lambda: MusicScene("menu", journal, None)}
    manager = SceneManager(factories, MusicScene("battle", journal, MusicId.BACKGROUND), music=mixer)

    manager.switch_to(SceneId.MAIN_MENU)

    assert backend.music.calls[-1][0] == "fadeout"


@pytest.mark.parametrize(
    ("scene_class", "expected"),
    [(LoadingScene, None), (MainMenuScene, MusicId.BACKGROUND)],
    ids=["loading is silent", "main menu has music"],
)
def test_scenes_declare_their_music(scene_class, expected):
    assert scene_class.music is expected


def test_shutdown_exits_the_active_scene_once():
    journal = []
    manager = make_manager(journal)

    manager.shutdown()
    manager.shutdown()

    assert journal == ["enter loading", "exit loading"]


def test_the_application_lifetime_runs_until_quit_is_requested():
    lifetime = ApplicationLifetime()
    assert lifetime.is_running

    lifetime.request_quit()
    lifetime.request_quit()

    assert not lifetime.is_running
