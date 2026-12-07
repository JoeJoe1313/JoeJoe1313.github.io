"""Turn a saved Claude Docs read result into plain text.

The Claude Docs connector returns a document's tab as XML inside JSON. A large read
is saved to a file instead of shown. This script turns that file into text, with
Markdown headings and table cells separated by " | ", so it can be read in parts.

Usage: python3 -I doc_to_text.py SAVED_RESULT OUTPUT_TXT
"""

import html
import json
import re
import sys
from pathlib import Path


def extract_xml(raw: str) -> tuple[str, bool]:
    """Return the document XML, and whether the read was complete."""
    text = raw.lstrip()
    if text.startswith("<"):
        return text, True
    try:
        data, _ = json.JSONDecoder().raw_decode(text)
    except json.JSONDecodeError as error:
        raise ValueError(f"not a Claude Docs read result: {error}") from error
    if isinstance(data, list) and data and "text" in data[0]:
        return extract_xml(data[0]["text"])
    payload = data.get("data", data) if isinstance(data, dict) else {}
    if not isinstance(payload, dict) or "xml" not in payload:
        raise ValueError("no document XML in the read result")
    return payload["xml"], bool(payload.get("complete", True))


def xml_to_text(xml: str) -> str:
    """Keep the words, headings, chips, and table structure; drop the markup."""
    text = re.sub(
        r"<paragraph[^>]*\bheading=.(\d).[^>]*>",
        lambda m: "\n\n" + "#" * int(m.group(1)) + " ",
        xml,
    )
    text = re.sub(
        r"<(paragraph|listItem|row|codeBlock|pending|widget)\b[^>]*>", "\n", text
    )
    text = re.sub(r"<cell\b[^>]*>", " | ", text)
    text = re.sub(r"<date\b[^>]*\bvalue=.([0-9-]+).[^>]*/>", r"\1", text)
    text = re.sub(r"<mention\b[^>]*\bname='([^']+)'[^>]*/>", r"@\1", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    return html.unescape(text).strip() + "\n"


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    xml, complete = extract_xml(Path(argv[1]).read_text())
    text = xml_to_text(xml)
    Path(argv[2]).write_text(text)
    print(f"Wrote {len(text):,} characters to {argv[2]}")
    if not complete:
        print("Warning: the read was partial. Read the rest with its 'next' keys.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
