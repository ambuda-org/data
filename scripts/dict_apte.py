#!/usr/bin/env python3
"""Generate Apte (1890) dictionary XML file.

This script fetches the Apte Practical Sanskrit-English Dictionary
data from CDSL (Cologne Digital Sanskrit Lexicon), processes it with
complex transformations including compound extraction, and generates
a standardized XML file for version control.
"""

import re
import xml.etree.ElementTree as ET
from pathlib import Path

import sandhi_utils
from dict_utils import (
    fetch_bytes,
    iter_entries_as_xml,
    standardize_key,
    unzip_and_read,
    write_dictionary_xml,
)

# Data source
ZIP_URL = "https://www.sanskrit-lexicon.uni-koeln.de/scans/AP90Scan/2020/downloads/ap90xml.zip"

# Output configuration
PROJECT_DIR = Path(__file__).parent.parent
OUTPUT_PATH = PROJECT_DIR / "dictionaries" / "apte.xml"


def delete_ab_pb(cur, prev):
    """Delete malformed page break annotations."""
    cur.tag = cur.text = None
    cur.text = None

    # Delete wrapping parens.
    assert prev.tail.endswith("(")
    assert cur.tail.startswith(")")
    prev.tail = prev.tail[:-1]
    cur.tail = cur.tail[1:]


def delete_malformed_pb_annotations(xml):
    """Delete malformed page break annotations from XML.

    :param xml: the XML element to clean
    """
    ab_parents = xml.findall(".//ab[.='pb']/..")
    for parent in ab_parents:
        for i, child in enumerate(parent):
            if child.tag == "ab" and child.text == "pb":
                prev = parent[i - 1]
                cur = parent[i]
                delete_ab_pb(cur, prev)


def trim_b_whitespace(xml):
    """Extra space found on various elements, e.g. <b> Comp.</b>

    :param xml: the XML element to clean
    """
    for b in xml.findall(".//b"):
        b.text = b.text.strip()


def transform_line_breaks(xml):
    """Use <lb> for line breaks to match MW conventions.

    :param xml: the XML element to transform
    """
    for div in xml.findall(".//div[@n='1']"):
        assert div.text is None
        div.tag = "lb"
        div.attrib = {}


def make_compounds(first_word, groups):
    """Generate compound entries from the base word and groups.

    :param first_word: the base word
    :param groups: list of element groups for compounds
    :yields: tuples of (compound_word, element_group)
    """
    if first_word[-1] in "MH":
        first_word = first_word[:-1]

    for group in groups:
        child = group[0]
        # Case 1: simple and well-formed
        if re.fullmatch(r"\w+", child.text):
            samasa = sandhi_utils.apply(first_word, child.text)
            group[0].text = first_word + "\u2014" + group[0].text
            yield samasa, group

        # Case 2: other
        else:
            # I'll support this gradually, but there's too much noise in the data
            # right now.
            pass


def split_on(xs, fn):
    """Split a list of items on a predicate function.

    :param xs: list of items to split
    :param fn: predicate function
    :yields: sublists split by predicate
    """
    buf = []
    for x in xs:
        if fn(x):
            if buf:
                yield buf
            buf = []
        else:
            buf.append(x)
    if buf:
        yield buf


def explode_entries(xml):
    """Extract base entry and compound entries from XML.

    :param xml: the XML element to explode
    :yields: tuples of (key, value_bytes)
    """
    # TODO: investigate key2
    base_word = xml.find("./h/key1").text
    body = xml.find("./body")

    # First, yield the full entry with all compounds.
    # Once our compound parsing has ~100% coverage, we can trim this down.
    yield base_word, ET.tostring(body, encoding="unicode")

    # Find elements after the "Comp." marker.
    comp_elements = None
    for i, child in enumerate(body):
        if child.tag == "b" and child.text == "Comp.":
            comp_elements = body[i + 1 :]
            break
    if not comp_elements:
        return

    # \u2014 is a long dash ('—') and marks a new entry.
    groups = list(
        split_on(comp_elements, lambda e: e.tag == "b" and e.text == "\u2014")
    )
    # The first group (before the first dash) is just junk (e.g. page break
    # elements) -- ignore.
    groups = groups[1:]

    for compound, elems in make_compounds(base_word, groups):
        body[:] = elems
        yield compound, ET.tostring(body, encoding="unicode")


def process_entries(xml_blob: bytes):
    """Process dictionary entries from XML blob.

    :param xml_blob: the raw XML data from CDSL
    :yields: tuples of (standardized_key, value)
    """
    for _, xml in iter_entries_as_xml(xml_blob):
        trim_b_whitespace(xml)
        delete_malformed_pb_annotations(xml)
        transform_line_breaks(xml)

        for raw_key, blob in explode_entries(xml):
            standard_key = standardize_key(raw_key)
            yield standard_key, blob


def run():
    """Main function to fetch and process Apte dictionary."""
    title = "Apte Practical Sanskrit-English Dictionary (1890)"

    print(f"Fetching {title} data from CDSL...")
    zip_bytes = fetch_bytes(ZIP_URL)

    print(f"Extracting {title} XML data...")
    xml_blob = unzip_and_read(zip_bytes, "xml/ap90.xml")

    print(f"Processing {title} entries...")
    entries = process_entries(xml_blob)

    print(f"Writing {title} to {OUTPUT_PATH}...")
    write_dictionary_xml(OUTPUT_PATH, entries)

    print("Done.")
    return True


if __name__ == "__main__":
    run()
