"""TextCache: each (text, color) is rendered once, and the cache can never grow without limit."""

import pygame

from ui.text_cache import MAX_CACHED_TEXTS, TextCache

WHITE, RED = (255, 255, 255), (255, 0, 0)


def cache():
    pygame.font.init()
    return TextCache(pygame.font.Font(None, 12))


def test_the_same_text_and_color_is_rendered_once_and_reused():
    texts = cache()

    first = texts.get("ROUND 1/5", WHITE)

    assert texts.get("ROUND 1/5", WHITE) is first
    assert texts.get("ROUND 1/5", RED) is not first
    assert texts.size == 2


def test_a_full_cache_starts_over_instead_of_growing():
    texts = cache()
    for number in range(MAX_CACHED_TEXTS):
        texts.get(str(number), WHITE)
    assert texts.size == MAX_CACHED_TEXTS

    texts.get("one more", WHITE)

    assert texts.size == 1
