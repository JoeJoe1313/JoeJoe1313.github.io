"""Series plugin for Pelican.

This plugin extends the original series plugin
by FELD Boris <lothiraldan@gmail.com>

Joins articles in a series and provides variables to
manage the series in the template.
"""

from collections import defaultdict
from dataclasses import dataclass
from operator import attrgetter, itemgetter

from pelican import signals

ordered_articles_all = {}
ordered_pages_all = {}


def generate_serie(series_name, series_items, sort_key):
    forced_order_items = [i for i in series_items if i["index"] != 0]
    forced_order_items.sort(key=itemgetter("index"))

    custom_order_items = [i for i in series_items if i["index"] == 0]
    custom_order_items.sort(key=itemgetter(sort_key))

    all_items = forced_order_items + custom_order_items
    ordered_items = [i["content"] for i in all_items]

    for index, page in enumerate(ordered_items):
        page.series = {
            "name": series_name,
            "index": index + 1,
            "all": ordered_items,
            "all_previous": ordered_items[0:index],
            "all_next": ordered_items[index + 1 :],
        }

        if index > 0:
            page.series["previous"] = ordered_items[index - 1]
        else:
            page.series["previous"] = None

        try:
            page.series["next"] = ordered_items[index + 1]
        except IndexError:
            page.series["next"] = None

    return ordered_items


def aggregate_series(generator):
    generator.context["series"] = {}

    series = defaultdict(list)

    # This cycles through all articles in the given generator
    # and collects the 'series' metadata, if present.
    # The 'series_index' metadata is also stored, if specified
    for article in generator.articles:
        if "series" in article.metadata:
            article_entry = {
                "index": int(article.metadata.get("series_index", 0)),
                "date": article.metadata["date"],
                "content": article,
            }

            series[article.metadata["series"]].append(article_entry)

    for series_name, series_items in series.items():
        ordered_items = generate_serie(series_name, series_items, "date")

        generator.context["series"][series_name] = ordered_items
        ordered_articles_all[series_name] = ordered_items


def aggregate_series_pages(generator):
    generator.context["series"] = {}

    series = defaultdict(list)

    for page in generator.pages:
        if "series" in page.metadata:
            page_entry = {
                "index": int(page.metadata.get("series_index", 0)),
                "content": page,
            }

            series[page.metadata["series"]].append(page_entry)

    for series_name, series_items in series.items():
        ordered_items = generate_serie(series_name, series_items, "title")

        generator.context["series"][series_name] = ordered_items
        ordered_pages_all[series_name] = ordered_items


def onGeneratorsFinalized(generators):
    for generator in generators:
        generator.context["article_series"] = ordered_articles_all
        generator.context["page_series"] = ordered_pages_all


@dataclass
class SeriesEntry:
    """One series in a posts listing: the parts the listing holds, in reading order."""

    name: str
    series_parts: list

    @property
    def newest(self):
        return max(self.series_parts, key=attrgetter("date"))

    @property
    def date(self):
        return self.newest.date

    @property
    def locale_date(self):
        return self.newest.locale_date


def series_entries(posts):
    """Show each series in a listing as one entry, the `series_entries` filter.

    A series with at least two parts in `posts` becomes a `SeriesEntry`, at the
    place of its newest part, and its other parts leave the list. Other posts,
    and a series with only one part in `posts`, stay as they are.
    """
    posts = list(posts)
    listed = {id(post) for post in posts}
    entries = []
    for post in posts:
        series = getattr(post, "series", None)
        parts = [p for p in series["all"] if id(p) in listed] if series else []
        if len(parts) < 2:
            entries.append(post)
            continue
        entry = SeriesEntry(series["name"], parts)
        if entry.newest is post:
            entries.append(entry)
    return entries


def add_filters(generator):
    generator.env.filters["series_entries"] = series_entries


def register():
    signals.generator_init.connect(add_filters)
    signals.article_generator_finalized.connect(aggregate_series)
    signals.page_generator_finalized.connect(aggregate_series_pages)
    signals.all_generators_finalized.connect(onGeneratorsFinalized)
