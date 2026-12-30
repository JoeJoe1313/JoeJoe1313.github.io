"""Detect personal data with Presidio."""

from masking import Span
from presidio_analyzer import AnalyzerEngine, Pattern, PatternRecognizer

ENTITIES = [
    "PERSON",
    "EMAIL_ADDRESS",
    "PHONE_NUMBER",
    "CREDIT_CARD",
    "IBAN_CODE",
    "LOCATION",
    "CUSTOMER_NUMBER",
]

analyzer = AnalyzerEngine()
analyzer.registry.add_recognizer(
    PatternRecognizer(
        supported_entity="CUSTOMER_NUMBER",
        patterns=[Pattern("customer number", r"\bCUST-\d{6}\b", score=1.0)],
    )
)


def presidio(text: str) -> list[Span]:
    results = analyzer.analyze(
        text, language="en", entities=ENTITIES, score_threshold=0.35
    )
    return [Span(r.start, r.end, r.entity_type) for r in results]
