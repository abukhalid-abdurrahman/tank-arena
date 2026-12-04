import numpy as np
import pytest

from audio_engine.validation import loop_seam_ratio
from conftest import LOOP_IDS, SHORT, SOUND_IDS
from core.exceptions import ParameterError
from core.generation_context import GenerationContext
from presets.default_presets import PRESETS, preset_names
from sounds.music.background_music import BackgroundMusic
from sounds.music.composer import Composer

REQUIRED = {
    "tank_engine", "tank_movement", "tank_shooting", "projectile_impact", "wall_collision",
    "explosion", "bonus_pickup", "player_damage", "victory", "defeat", "menu_navigation",
    "button_selection", "background_music",
}


def test_all_required_sounds_are_registered():
    assert REQUIRED <= set(SOUND_IDS)


@pytest.mark.parametrize("name", SOUND_IDS)
def test_samples_are_finite_audible_and_unclipped(rendered, name):
    buffer = rendered[name]
    assert np.isfinite(buffer.samples).all()
    assert 0.05 < buffer.peak < 1.0
    assert np.sqrt(np.mean(buffer.samples ** 2)) > 0.005
    assert np.abs(buffer.samples.mean(axis=0)).max() < 0.02  # no DC offset


@pytest.mark.parametrize("name", SOUND_IDS)
def test_duration_rate_and_channels(engine, rendered, name):
    parameters = engine.registry.get(name).resolve(SHORT.get(name, {}))
    buffer = rendered[name]
    assert buffer.sample_rate == 44_100
    assert buffer.frames == round(parameters["duration"] * 44_100)
    assert buffer.channels == (2 if name == "background_music" else 1)


@pytest.mark.parametrize("name", SOUND_IDS)
def test_same_seed_is_reproducible(engine, rendered, name):
    again = engine.render(name, SHORT.get(name), seed=42).buffer
    np.testing.assert_array_equal(again.samples, rendered[name].samples)


@pytest.mark.parametrize("name", SOUND_IDS)
def test_other_seed_gives_a_variation(engine, rendered, name):
    other = engine.render(name, SHORT.get(name), seed=43).buffer
    assert not np.array_equal(other.samples, rendered[name].samples)


@pytest.mark.parametrize("name", SOUND_IDS)
def test_parameter_limits(engine, name):
    for parameter in engine.registry.get(name).PARAMETERS:
        if parameter.choices:
            continue
        for value in (parameter.minimum, parameter.maximum):
            if name == "background_music" and parameter.name == "duration":
                value = min(value, 20)
            overrides = {**SHORT.get(name, {}), parameter.name: value}
            assert engine.render(name, overrides, seed=1).buffer.peak <= 1.0


@pytest.mark.parametrize("name", LOOP_IDS)
@pytest.mark.parametrize("seed", [0, 7, 99])
def test_loops_have_compatible_boundaries(engine, name, seed):
    assert loop_seam_ratio(engine.render(name, SHORT.get(name), seed=seed).buffer) <= 1.5


def test_loop_check_detects_a_broken_seam(rendered):
    buffer = rendered["tank_engine"]
    broken = buffer.samples.copy()
    broken[-1] = broken[0] + 0.8
    assert loop_seam_ratio(type(buffer)(broken, buffer.sample_rate)) > 1.5


@pytest.mark.parametrize("name", sorted(PRESETS))
def test_presets_are_valid(engine, name):
    for preset in preset_names(name)[1:]:
        engine.registry.get(name).resolve(PRESETS[name][preset])


@pytest.mark.parametrize("bad", [{"duration": -1}, {"intensity": 2}, {"pitch": "high"},
                                 {"duration": float("nan")}, {"unknown": 1}])
def test_invalid_parameters_are_rejected(engine, bad):
    with pytest.raises(ParameterError):
        engine.render("explosion", bad)


@pytest.mark.parametrize("parameters", [{"bpm": 90}, {"key": "A"}, {"scale": "major"},
                                        {"lead_instrument": "brass"}, {"drum_volume": 0.0}])
def test_music_options_change_the_result(engine, rendered, parameters):
    changed = engine.render("background_music", {**SHORT["background_music"], **parameters}, seed=42).buffer
    assert not np.array_equal(changed.samples, rendered["background_music"].samples)


def test_music_holds_whole_bars():
    assert BackgroundMusic.bar_count(60, 140) == 35


def test_music_repeats_its_main_theme():
    composer = Composer(GenerationContext(44_100, 5).rng("composition"))
    lead = lambda bar: [e for e in composer.bar(bar, 32) if e.part == "lead"]
    assert lead(0) == lead(4) == lead(12)  # A A B A
    assert lead(0) != lead(8)
