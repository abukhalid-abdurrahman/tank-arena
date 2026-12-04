"""Guards that the asset catalog and the assets/ directory stay in sync."""

import pytest

from paths import ASSETS_DIR
from resources.asset_catalog import ALL_CATALOGS, SoundId
from resources.errors import AssetLoadError
from resources.resource_manager import ResourceManager

ALL_ASSET_IDS = [asset_id for catalog in ALL_CATALOGS for asset_id in catalog]


@pytest.mark.parametrize("asset_id", ALL_ASSET_IDS, ids=lambda asset_id: f"{type(asset_id).__name__}.{asset_id.name}")
def test_every_cataloged_asset_exists_on_disk(asset_id):
    assert (ASSETS_DIR / asset_id.value).is_file()


def test_catalog_paths_are_unique():
    paths = [asset_id.value for asset_id in ALL_ASSET_IDS]

    assert len(paths) == len(set(paths))


def test_missing_asset_raises_clear_error(tmp_path):
    resources = ResourceManager(assets_root=tmp_path)

    with pytest.raises(AssetLoadError, match="not found.*explosion.wav"):
        resources.get_sound(SoundId.EXPLOSION)
