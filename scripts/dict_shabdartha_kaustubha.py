#!/usr/bin/env python3
"""Generate Shabdarthakaustubha dictionary XML file.

This script fetches the Shabdarthakaustubha (Sanskrit-Kannada) dictionary
data from GitHub (stardict format), processes it, and generates a
standardized XML file for version control.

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
RAW_URL = "https://raw.githubusercontent.com/indic-dict/stardict-sanskrit/master/sa-head/other-indic-entries/shabdArtha_kaustubha/shabdArtha_kaustubha.babylon"

# Output configuration
PROJECT_DIR = Path(__file__).parent.parent
OUTPUT_PATH = PROJECT_DIR / "dictionaries" / "shabdartha_kaustubha.xml"


def create_entries(key: str, body: str) -> Iterator[tuple[str, str]]:
    """Process a stardict entry and yield standardized entries.

    :param key: the dictionary key
    :param body: the entry body
    :yields: tuples of (standardized_key, value)
    """
    # Skip keys that have characters we don't recognize.
    # a-zA-Z -- Sanskrit letters
    # | -- separator (for multiple headwords)
    if not re.match(r"^[a-zA-Z|]+$", key):
        print(f"  bad key: {key}")
        return

    body = re.sub(r"\[(.*)\]", r"<lb/><b>\1</b>", body)

    # Per Vishvas, '|' divides headwords.
    for k in key.split("|"):
        k = standardize_key(k)
        yield k, f"<s>{body}</s>"


def process_entries(dict_blob: str) -> Iterator[tuple[str, str]]:
    """Iterate over all entries in the dictionary.

    :param dict_blob: the full dictionary string.
    :yields: tuples of (standardized_key, value)
    """
    buf = []
    for line in dict_blob.splitlines():
        if line.startswith("#"):
            continue

        line = line.strip()
        if line:
            line = transliterate(line, Scheme.Devanagari, Scheme.Slp1)
            # Standardize on CDSL conventions, mostly
            line = line.replace("<br>", "<lb/>")
            buf.append(line)
        elif buf:
            key, body = buf
            yield from create_entries(key, body)
            buf = []
    if buf:
        key, body = buf
        yield from create_entries(key, body)


def run():
    """Main function to fetch and process Shabdarthakaustubha dictionary."""
    title = "Shabdarthakaustubha"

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
