#!/usr/bin/env python3
"""Generate Amarakosha dictionary XML file.

This script fetches the Amarakosha dictionary data from GitHub (stardict format),
processes it, and generates a standardized XML file for version control.

The input data file is a stardict file in a simple format:
    <key1>
    <value1>

    <key2>
    <value2>

where each value is on a single line.
"""

import re
from collections.abc import Iterator
from pathlib import Path

from vidyut.lipi import transliterate, Scheme

from dict_utils import (
    fetch_text,
    standardize_key,
    write_dictionary_xml,
)

# Data source
RAW_URL = "https://raw.githubusercontent.com/indic-dict/stardict-sanskrit/master/sa-head/sa-entries/amara-onto/amara-onto.babylon"

# Output configuration
PROJECT_DIR = Path(__file__).parent.parent
OUTPUT_PATH = PROJECT_DIR / "dictionaries" / "amarakosha.xml"


def create_entries(deva_key: str, body: str) -> Iterator[tuple[str, str]]:
    """For the given stardict entry, yield at most one entry.

    We use `yield` because this simplifies our calling logic. Callers can simply
    use `yield from ...` to yield data if it's present.

    :param deva_key: the Devanagari key
    :param body: the entry body
    :yields: tuples of (standardized_key, value)
    """
    if "_" in deva_key:
        print(f"  bad key: {deva_key}")
        return

    # In other stardict files, "|" separates multiple key words. So, check that
    # we have exactly one here.
    assert "|" not in deva_key

    # In the input files, separate lines are consistently separated with a
    # double <br>.
    lines = [x.strip() for x in body.split("<br><br>")]
    # There are other fields here, but these five are most essential.
    key_and_lex, meaning, synonyms, citation, verse = lines[:5]
    lex_key, lex = key_and_lex.split()
    assert deva_key == lex_key

    # Create a standardized lookup key.
    key = transliterate(deva_key, Scheme.Devanagari, Scheme.Slp1)
    key = standardize_key(key)

    # The lexical data uses the danda to abbreviate the entry. Instead, use the
    # lāghava, which is more appropriate.
    lex = lex.replace("।", "॰")

    # Improve the display of synonym and verse data.
    synonyms = synonyms.replace(",", ", ").replace(":", " — ")
    verse = verse.replace(".।", "॥")
    verse = verse.replace("॥", " ॥")

    # Reshape data to XML, which we can interpret at serving time.
    verse_xml_fragment = re.sub(r"।\s*", " ।</l><l>", verse)
    entry = "".join(
        [
            "<body><s>",
            f"<p>{deva_key} <lex>{lex}</lex> {meaning}। {synonyms}।</p><lb/>",
            f"<quote><lg><l>{verse_xml_fragment}</l></lg><lb/>"
            f"<cite>{citation}</cite></quote></s></body>",
        ]
    )
    yield key, entry


def process_entries(dict_blob: str) -> Iterator[tuple[str, str]]:
    """Iterate over all entries in the dictionary.

    :param dict_blob: the full dictionary string.
    :yields: tuples of (standardized_key, value)
    """
    buf = []
    for line in dict_blob.splitlines():
        # Ignore comments.
        if line.startswith("#"):
            continue

        line = line.strip()
        if line:
            buf.append(line)
        elif buf:
            key, body = buf
            yield from create_entries(key, body)
            buf = []
    if buf:
        key, body = buf
        yield from create_entries(key, body)


def run():
    """Main function to fetch and process Amarakosha dictionary."""
    title = "अमरकोशः"

    print(f"Fetching {title} data from GitHub...")
    text_blob = fetch_text(RAW_URL)

    print(f"Processing {title} entries...")
    entries = process_entries(text_blob)

    print(f"Writing {title} to {OUTPUT_PATH}...")
    write_dictionary_xml(OUTPUT_PATH, entries)

    print("Done.")
    return True


if __name__ == "__main__":
    run()
