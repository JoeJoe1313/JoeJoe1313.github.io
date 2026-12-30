"""Replace personal data with numbered placeholders, and put it back.

The detector is passed in: any function that takes a text and returns spans.
"""

import re
from typing import Callable, Iterable, NamedTuple

PLACEHOLDER = re.compile(r"\[[A-Z_]+_[0-9]+\]")


class Span(NamedTuple):
    start: int
    end: int
    label: str


def merge(spans: Iterable[Span]) -> list[Span]:
    """Join overlapping spans, and keep the label of the longest one."""
    merged: list[Span] = []
    longest = 0
    for span in sorted(spans, key=lambda s: (s.start, s.start - s.end)):
        length = span.end - span.start
        if merged and span.start < merged[-1].end:
            last = merged[-1]
            label = span.label if length > longest else last.label
            merged[-1] = Span(last.start, max(last.end, span.end), label)
            longest = max(longest, length)
        else:
            merged.append(span)
            longest = length
    return merged


class Masker:
    """The placeholders of one conversation."""

    def __init__(self, detect: Callable[[str], Iterable[Span]]):
        self.detect = detect
        self.values: dict[str, str] = {}
        self.placeholders: dict[tuple[str, str], str] = {}

    def mask(self, text: str) -> str:
        parts, end = [], 0
        for span in merge(self.detect(text)):
            value = text[span.start : span.end]
            parts += [text[end : span.start], self._placeholder(span.label, value)]
            end = span.end
        return "".join(parts) + text[end:]

    def unmask(self, text: str) -> str:
        return PLACEHOLDER.sub(lambda m: self.values.get(m[0], m[0]), text)

    def _placeholder(self, label: str, value: str) -> str:
        key = (label, value.casefold())
        if key not in self.placeholders:
            same = sum(known == label for known, _ in self.placeholders)
            self.placeholders[key] = f"[{label}_{same + 1}]"
            self.values[self.placeholders[key]] = value
        return self.placeholders[key]
