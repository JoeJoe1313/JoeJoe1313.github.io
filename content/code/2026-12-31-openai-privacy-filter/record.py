"""Run the detectors on the test sets, and save what they find for evaluate.py."""

import json
import statistics
import time

from detect_presidio import presidio
from detect_privacy_filter import HIGHER_RECALL, model, privacy_filter
from evaluate import FOLDER, load_texts
from masking import Span
from presidio_analyzer import AnalyzerEngine

defaults = AnalyzerEngine()


def presidio_defaults(text):
    results = defaults.analyze(text, language="en")
    return [Span(r.start, r.end, r.entity_type) for r in results]


def record(detect, texts):
    detect("The first call is slower, so it isn't timed.")
    found, seconds = [], []
    for text, _ in texts:
        start = time.perf_counter()
        found.append(sorted(detect(text)))
        seconds.append(time.perf_counter() - start)
    print(f"{detect.__name__}: {statistics.median(seconds) * 1000:.1f} ms per text")
    return found


texts = load_texts()
recorded = {
    "Presidio, defaults": {"messages": record(presidio_defaults, texts["messages"])},
    "Presidio, configured": {"messages": record(presidio, texts["messages"])},
    "Privacy Filter": {n: record(privacy_filter, texts[n]) for n in texts},
}
model.set_viterbi_decoder(calibration_path=HIGHER_RECALL)
recorded["Privacy Filter, higher recall"] = {
    n: record(privacy_filter, texts[n]) for n in texts
}

blocks = []
for detector, sets in recorded.items():
    inner = ",\n".join(
        f"{json.dumps(name)}: [\n" + ",\n".join(map(json.dumps, found)) + "\n]"
        for name, found in sets.items()
    )
    blocks.append(f"{json.dumps(detector)}: {{\n{inner}\n}}")
(FOLDER / "detections.json").write_text("{\n" + ",\n".join(blocks) + "\n}\n", "utf-8")
