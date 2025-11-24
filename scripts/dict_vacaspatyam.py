#!/usr/bin/env python3
"""Generate Vacaspatyam dictionary XML file.

This script fetches the Vacaspatyam dictionary data from CDSL
(Cologne Digital Sanskrit Lexicon), processes it with custom text
transformations, and generates a standardized XML file for version control.
"""

import re
from pathlib import Path

from dict_utils import (
    fetch_bytes,
    iter_entries_as_xml,
    standardize_key,
    unzip_and_read,
    write_dictionary_xml,
)

# Data source
ZIP_URL = (
    "https://www.sanskrit-lexicon.uni-koeln.de/scans/VCPScan/2020/downloads/vcpxml.zip"
)

# Output configuration
PROJECT_DIR = Path(__file__).parent.parent
OUTPUT_PATH = PROJECT_DIR / "dictionaries" / "vacaspatyam.xml"


def make_text_blob(xml):
    """Transform XML element into cleaned text blob.

    :param xml: the XML element to process
    :return: cleaned and formatted text as XML string
    """
    body = xml.find("./body")

    # Add whitespace to each line by default. We'll strip it out if
    # the previous line has a hyphen.
    for lb in body.iter("lb"):
        lb.text = " "

    # vcp.xml has little useful structure, so we can discard it all.
    text = "".join(body.itertext())

    # Strip out page annotations.
    text = re.sub(r"\[Page.*?\]", "", text)

    # Soft hyphen -- allows web text to break here, but will otherwise render
    # text continuously.
    text = re.sub(r"\s*-\s*", "\u00ad", text)

    # Quotes -- generally noisy, so replace with regexes
    text = re.sub(r"\u201c(.*?)\u201d", r"<q>\1</q>", text)

    # Extract definition numbers and put each on their own lines
    buf = []
    n = 1
    tokens = text.split()
    for i, token in enumerate(tokens):
        if token == str(n) and (i < len(tokens) - 1 and tokens[i + 1] != "|"):
            buf.append(f"<lb/><b>{n}</b>")
            n += 1
        else:
            buf.append(token)
    text = " ".join(buf)

    # Use the degree sign for better readability.
    text = text.replace("0", "\u00b0")

    # Save as serialized XML
    return f"<body><s>{text}</s></body>"


def process_entries(xml_blob: bytes):
    """Process dictionary entries from XML blob.

    :param xml_blob: the raw XML data from CDSL
    :yields: tuples of (standardized_key, value)
    """
    for key, xml in iter_entries_as_xml(xml_blob):
        key = standardize_key(key)
        value = make_text_blob(xml)
        yield key, value


def run():
    """Main function to fetch and process Vacaspatyam dictionary."""
    title = "Vācaspatyam (1873)"

    print(f"Fetching {title} data from CDSL...")
    zip_bytes = fetch_bytes(ZIP_URL)

    print(f"Extracting {title} XML data...")
    xml_blob = unzip_and_read(zip_bytes, "xml/vcp.xml")

    print(f"Processing {title} entries...")
    entries = process_entries(xml_blob)

    print(f"Writing {title} to {OUTPUT_PATH}...")
    write_dictionary_xml(OUTPUT_PATH, entries)

    print("Done.")
    return True


if __name__ == "__main__":
    run()
