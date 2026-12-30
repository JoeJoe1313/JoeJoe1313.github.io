"""Score the recorded detections in detections.json.

A value is caught when the detected spans cover all its letters and digits,
whatever their label. In messages.txt, [[LABEL|value]] marks the values.
"""

import json
import re
from collections import Counter
from pathlib import Path

from contexts import sentences
from masking import Span, merge

FOLDER = Path(__file__).parent
MARKED = re.compile(r"\[\[([A-Z_]+)\|(.+?)\]\]")
KINDS = ("caught", "partly", "missed", "false alarm")


def parse(line):
    """Return the message without the markup, and the spans that it marked."""
    text, truth, end = "", [], 0
    for match in MARKED.finditer(line):
        text += line[end : match.start()]
        truth.append(Span(len(text), len(text) + len(match[2]), match[1]))
        text += match[2]
        end = match.end()
    return text + line[end:], truth


def load_texts():
    """Return the three test sets, as pairs of a text and its marked spans."""
    lines = {
        name: (FOLDER / f"{name}.txt").read_text("utf-8").splitlines()
        for name in ("messages", "clean")
    }
    return {
        "messages": [parse(line) for line in lines["messages"]],
        "clean": [(line, []) for line in lines["clean"]],
        "contexts": [
            (text, [Span(start, end, kind)])
            for kind, _, text, start, end in sentences()
        ],
    }


def load_detections():
    """Return the recorded spans, by detector and test set."""
    recorded = json.loads((FOLDER / "detections.json").read_text("utf-8"))
    return {
        detector: {
            name: [[Span(*span) for span in spans] for spans in texts]
            for name, texts in sets.items()
        }
        for detector, sets in recorded.items()
    }


def score(text, truth, found):
    """Sort the marked values, and the detections that match none of them."""
    covered = {i for span in found for i in range(span.start, span.end)}
    result = {kind: [] for kind in KINDS}
    for span in truth:
        characters = {i for i in range(span.start, span.end) if text[i].isalnum()}
        hits = len(characters & covered)
        kind = "partly" if hits else "missed"
        kind = "caught" if hits == len(characters) else kind
        result[kind].append(text[span.start : span.end])
    for span in merge(found):
        if not any(span.start < t.end and t.start < span.end for t in truth):
            result["false alarm"].append(text[span.start : span.end])
    return result


def score_all(texts, detections):
    total = {kind: [] for kind in KINDS}
    for (text, truth), found in zip(texts, detections, strict=True):
        for kind, values in score(text, truth, found).items():
            total[kind] += values
    return total


def count_contexts(detections):
    """Count the values that were caught, by kind and context."""
    counts = Counter()
    for (kind, context, text, start, end), found in zip(
        sentences(), detections, strict=True
    ):
        result = score(text, [Span(start, end, kind)], found)
        counts[kind, context] += len(result["caught"])
    return counts


if __name__ == "__main__":
    texts = load_texts()
    for detector, sets in load_detections().items():
        for name, detections in sets.items():
            print(f"{detector}, {name}")
            if name == "contexts":
                for (kind, context), caught in count_contexts(detections).items():
                    print(f"  {kind:14}{context:14}{caught:3} of 10")
                continue
            for kind, values in score_all(texts[name], detections).items():
                shown = "" if kind == "caught" else "  " + "; ".join(values)
                print(f"  {kind:12}{len(values):3}{shown}")
