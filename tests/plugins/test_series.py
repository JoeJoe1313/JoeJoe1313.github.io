"""Tests for the series_entries filter in plugins/series."""

from datetime import datetime
from types import SimpleNamespace

import pytest

from plugins.series.series import (
    SeriesEntry,
    add_filters,
    generate_serie,
    series_entries,
)

pytestmark = pytest.mark.unit


def make_post(title, day):
    date = datetime(2026, 12, day, 7, 0)
    return SimpleNamespace(
        title=title, date=date, locale_date=date.strftime("%a %d %B %Y")
    )


def make_series(name, posts, indexes=None):
    """Link the posts as the plugin does, ordered by date or by `indexes`."""
    indexes = indexes or [0] * len(posts)
    items = [
        {"index": index, "date": post.date, "content": post}
        for post, index in zip(posts, indexes)
    ]
    generate_serie(name, items, "date")


def test_a_series_becomes_one_entry_in_place_of_its_newest_part():
    first, other, second = make_post("A", 1), make_post("B", 2), make_post("C", 3)
    make_series("S", [first, second])

    entries = series_entries([second, other, first])

    assert entries == [SeriesEntry("S", [first, second]), other]


def test_an_oldest_first_listing_also_puts_a_series_at_its_newest_part():
    first, other, second = make_post("A", 1), make_post("B", 2), make_post("C", 3)
    make_series("S", [first, second])

    entries = series_entries([first, other, second])

    assert entries == [other, SeriesEntry("S", [first, second])]


def test_parts_keep_the_reading_order_that_series_index_sets():
    later, earlier = make_post("Part 1", 5), make_post("Part 2", 2)
    make_series("S", [later, earlier], indexes=[1, 2])

    entries = series_entries([earlier, later])

    assert entries == [SeriesEntry("S", [later, earlier])]


def test_a_series_with_one_part_in_the_listing_stays_a_post():
    note, article = make_post("Note", 1), make_post("Article", 2)
    make_series("S", [note, article])

    entries = series_entries([note])

    assert entries == [note]


@pytest.mark.parametrize(
    "count", [0, 1, 3], ids=["empty listing", "one post", "three posts"]
)
def test_posts_outside_a_series_stay_as_they_are(count):
    posts = [make_post(f"Post {day}", day) for day in range(1, count + 1)]

    entries = series_entries(posts)

    assert entries == posts


def test_a_generator_is_read_once_and_fully():
    first, second = make_post("A", 1), make_post("B", 2)
    make_series("S", [first, second])

    entries = series_entries(post for post in [second, first])

    assert entries == [SeriesEntry("S", [first, second])]


def test_an_entry_takes_its_date_from_its_newest_part():
    first, second = make_post("A", 1), make_post("B", 3)

    entry = SeriesEntry("S", [second, first])

    assert (entry.date, entry.locale_date) == (second.date, second.locale_date)


def test_add_filters_makes_series_entries_available_to_templates():
    generator = SimpleNamespace(env=SimpleNamespace(filters={}))

    add_filters(generator)

    assert generator.env.filters["series_entries"] is series_entries
