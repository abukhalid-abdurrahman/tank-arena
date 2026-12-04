import pytest

from paths import ASSETS_DIR
from resources.asset_catalog import WINDOW_ICON
from resources.errors import AssetLoadError
from resources.icon_loader import (
    ICO_DIRECTORY_ENTRY,
    ICO_HEADER,
    PNG_SIGNATURE,
    InvalidIcoError,
    load_window_icon,
    parse_ico,
)

ICON_TYPE = 1
BITS_PER_PIXEL = 32


def build_ico(images):
    """Assemble ICO bytes from (width, height, payload) tuples."""
    header = ICO_HEADER.pack(0, ICON_TYPE, len(images))
    data_offset = ICO_HEADER.size + len(images) * ICO_DIRECTORY_ENTRY.size
    directory, payloads = b"", b""
    for width, height, payload in images:
        directory += ICO_DIRECTORY_ENTRY.pack(
            width, height, 0, 0, 1, BITS_PER_PIXEL, len(payload), data_offset + len(payloads)
        )
        payloads += payload
    return header + directory + payloads


def test_parse_returns_every_embedded_image():
    data = build_ico([(16, 16, PNG_SIGNATURE + b"small"), (32, 32, PNG_SIGNATURE + b"large")])

    images = parse_ico(data)

    assert [(image.width, image.height) for image in images] == [(16, 16), (32, 32)]
    assert images[1].data == PNG_SIGNATURE + b"large"
    assert all(image.is_png for image in images)


def test_zero_dimension_means_256_pixels():
    (image,) = parse_ico(build_ico([(0, 0, PNG_SIGNATURE)]))

    assert (image.width, image.height) == (256, 256)


def test_bmp_entry_is_not_reported_as_png():
    (image,) = parse_ico(build_ico([(16, 16, b"BMP-DIB-DATA")]))

    assert not image.is_png


@pytest.mark.parametrize(
    "data",
    [
        pytest.param(b"\x00\x00", id="shorter than header"),
        pytest.param(ICO_HEADER.pack(0, 2, 0), id="cursor type instead of icon"),
        pytest.param(ICO_HEADER.pack(1, 1, 0), id="non-zero reserved field"),
        pytest.param(ICO_HEADER.pack(0, 1, 3), id="directory truncated"),
        pytest.param(build_ico([(16, 16, b"x" * 10)])[:-5], id="image data truncated"),
    ],
)
def test_malformed_ico_is_rejected(data):
    with pytest.raises(InvalidIcoError):
        parse_ico(data)


def test_project_icon_contains_png_images_up_to_256_pixels():
    images = parse_ico((ASSETS_DIR / WINDOW_ICON).read_bytes())

    assert all(image.is_png for image in images)
    assert max(image.area for image in images) == 256 * 256


def test_project_icon_loads_as_largest_surface():
    assert load_window_icon(ASSETS_DIR / WINDOW_ICON).get_size() == (256, 256)


def test_missing_icon_raises_asset_load_error(tmp_path):
    with pytest.raises(AssetLoadError, match="not found"):
        load_window_icon(tmp_path / "missing.ico")


def test_corrupt_icon_raises_asset_load_error(tmp_path):
    path = tmp_path / "corrupt.ico"
    path.write_bytes(b"not an icon")

    with pytest.raises(AssetLoadError, match="Invalid .ico"):
        load_window_icon(path)
