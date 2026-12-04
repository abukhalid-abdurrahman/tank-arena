"""A small generic load-once cache.

The cache knows nothing about pygame: it is given a ``load`` function and
guarantees that function runs at most once per key. That makes the caching
policy reusable for images, sounds and fonts alike, and testable without
any real files.
"""

from typing import Callable, Dict, Generic, Hashable, TypeVar

AssetKey = TypeVar("AssetKey", bound=Hashable)
LoadedAsset = TypeVar("LoadedAsset")


class AssetCache(Generic[AssetKey, LoadedAsset]):
    """Loads a value on first request and serves the same instance afterwards."""

    def __init__(self, load: Callable[[AssetKey], LoadedAsset]) -> None:
        self._load = load
        self._loaded: Dict[AssetKey, LoadedAsset] = {}

    def get(self, key: AssetKey) -> LoadedAsset:
        if key not in self._loaded:
            self._loaded[key] = self._load(key)
        return self._loaded[key]

    def clear(self) -> None:
        """Drop every cached value.

        pygame frees a Surface or Sound when the last reference to it is gone,
        so clearing the cache releases memory unless gameplay code still holds
        its own reference.
        """
        self._loaded.clear()

    def __contains__(self, key: object) -> bool:
        return key in self._loaded

    def __len__(self) -> int:
        return len(self._loaded)
