#!/usr/bin/env python3
"""Generate Shabdakalpadruma dictionary XML file.

This script fetches the Shabdakalpadruma dictionary data from CDSL
(Cologne Digital Sanskrit Lexicon), processes it, and generates a
standardized XML file for version control.
"""

from pathlib import Path

from dict_utils import (
    fetch_bytes,
    iter_entries_as_strings,
    standardize_key,
    unzip_and_read,
    write_dictionary_xml,
)

# Data source
ZIP_URL = (
    "https://www.sanskrit-lexicon.uni-koeln.de/scans/SKDScan/2020/downloads/skdxml.zip"
)

# Output configuration
PROJECT_DIR = Path(__file__).parent.parent
OUTPUT_PATH = PROJECT_DIR / "dictionaries" / "shabdakalpadruma.xml"


def process_entries(xml_blob: bytes):
    """Process dictionary entries from XML blob.

    :param xml_blob: the raw XML data from CDSL
    :yields: tuples of (standardized_key, value)
    """
    for key, value in iter_entries_as_strings(xml_blob):
        key = standardize_key(key)
        yield key, value


def run():
    """Main function to fetch and process Shabdakalpadruma dictionary."""
    title = "Śabdakalpadrumaḥ (1886)"

    print(f"Fetching {title} data from CDSL...")
    zip_bytes = fetch_bytes(ZIP_URL)

    print(f"Extracting {title} XML data...")
    xml_blob = unzip_and_read(zip_bytes, "xml/skd.xml")

    print(f"Processing {title} entries...")
    entries = process_entries(xml_blob)

    print(f"Writing {title} to {OUTPUT_PATH}...")
    write_dictionary_xml(OUTPUT_PATH, entries)

    print("Done.")
    return True


if __name__ == "__main__":
    run()
