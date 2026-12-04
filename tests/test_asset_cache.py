from resources.asset_cache import AssetCache


class CountingLoader:
    """Fake load function that records every key it is asked to load."""

    def __init__(self):
        self.loaded_keys = []

    def __call__(self, key):
        self.loaded_keys.append(key)
        return object()


def test_first_request_loads_the_asset():
    loader = CountingLoader()
    cache = AssetCache(loader)

    cache.get("tank")

    assert loader.loaded_keys == ["tank"]
    assert "tank" in cache


def test_repeated_requests_return_the_same_instance_without_reloading():
    loader = CountingLoader()
    cache = AssetCache(loader)

    first = cache.get("tank")
    second = cache.get("tank")

    assert first is second
    assert loader.loaded_keys == ["tank"]


def test_different_keys_are_cached_independently():
    cache = AssetCache(CountingLoader())

    assert cache.get("tank") is not cache.get("shell")
    assert len(cache) == 2


def test_clear_releases_everything_and_next_request_reloads():
    loader = CountingLoader()
    cache = AssetCache(loader)
    cache.get("tank")

    cache.clear()

    assert len(cache) == 0
    cache.get("tank")
    assert loader.loaded_keys == ["tank", "tank"]


def test_failed_load_is_not_cached():
    attempts = []

    def flaky_load(key):
        attempts.append(key)
        if len(attempts) == 1:
            raise OSError("disk hiccup")
        return key.upper()

    cache = AssetCache(flaky_load)

    try:
        cache.get("tank")
    except OSError:
        pass

    assert "tank" not in cache
    assert cache.get("tank") == "TANK"
