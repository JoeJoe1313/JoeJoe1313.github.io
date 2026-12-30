"""Detect personal data with OpenAI's Privacy Filter, running locally."""

from pathlib import Path

from masking import Span
from opf import OPF

HIGHER_RECALL = Path(__file__).with_name("higher_recall.json")

model = OPF(device="cpu")


def privacy_filter(text: str) -> list[Span]:
    spans = model.redact(text).detected_spans
    return [
        Span(s.start, s.end, s.label.removeprefix("private_").upper()) for s in spans
    ]
