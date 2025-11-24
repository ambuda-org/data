#!/usr/bin/env python3
"""Generate Apte Sanskrit-Hindi dictionary XML file.

This script fetches Apte's Sanskrit-Hindi dictionary data from Professor Amba
Kulkarni's group at the University of Hyderabad. The dictionary is sharded
into several XML files by first letter.

Example file:
    https://github.com/samsaadhanii/scl/blob/master/MT/data/hi/Apte_dict/au.xml

Example entry:
    <lexhead no="2">
    <dentry>औक्थिक्यम्</dentry>
    <prAwipaxikam>औक्थिक्य</prAwipaxikam>
    <grammar>नपुं*</grammar>
    <etymology>[उक्थ+ठक्+ष्यञ्]</etymology>
    <sense no="1">उक्थ का पाठ</sense>
    </lexhead>
"""

import xml.etree.ElementTree as ET
from collections.abc import Iterator
from pathlib import Path

from vidyut.lipi import transliterate, Scheme

from dict_utils import (
    fetch_text,
    standardize_key,
    write_dictionary_xml,
)

# All of the first letters used in the dictionary data.
LETTERS = [
    "a",
    "aa",
    "i",
    "ii",
    "u",
    "uu",
    "q",
    # "r̥̄" is in `q.xml`. Not sure where "ḷ" is.
    "e",
    "ai",
    "o",
    "au",
    "k",
    "kh",
    "g",
    "gh",
    # Not sure where "ṅ" is.
    "c",
    "ch",
    "j",
    "jh",
    # Not sure where "ñ" is.
    "t",
    "th",
    "d",
    "dh",
    "nn",
    "w",
    "wh",
    "x",
    "xh",
    "n",
    "p",
    "ph",
    "b",
    "bh",
    "m",
    "y",
    "r",
    "l",
    "v",
    "sh",
    "ss",
    "s",
    "h",
]

# URL template for Apte data
URL_TEMPLATE = (
    "https://github.com/samsaadhanii/scl/raw/master/MT/data/hi/Apte_dict/{letter}.xml"
)

# Output configuration
PROJECT_DIR = Path(__file__).parent.parent
OUTPUT_PATH = PROJECT_DIR / "dictionaries" / "apte_sanskrit_hindi.xml"


def make_key(xml: ET.Element) -> str:
    """Create a standardized lookup key for this entry.

    Steps:
    1. Convert the dictionary key to SLP1, which is our convention for
       dictionary lookup keys.
    2. Standardize the key's spelling using `standardize_key`.

    :param xml: the dictionary entry to process.
    :return: standardized key
    """
    assert xml.tag in {"lexhead", "segmenthd"}, xml.tag
    key = xml.find("./dentry").text
    assert key

    key = transliterate(key, Scheme.Devanagari, Scheme.Slp1)
    key = standardize_key(key)
    return key


def make_value(xml: ET.Element) -> str:
    """Serialize the given XML entry to a Unicode string.

    ElementTree's default serialization will escape most Unicode characters and
    create an unsightly output. Instead, just produce a simple Unicode `str`.

    :param xml: the XML element to serialize
    :return: serialized XML as string
    """
    return ET.tostring(xml, encoding="unicode")


def make_entries(xml: ET.Element) -> Iterator[tuple[str, str]]:
    """Yield all entries in the given XML element.

    An element might contain multiple sub-elements. This function first yields the
    parent (root) element then yields all children in order.

    :param xml: a `lexhead` element
    :yields: tuples of (standardized_key, value)
    """
    assert xml.tag == "lexhead"
    children = xml.findall("./segmenthd")

    for child in children:
        # Remove this child so that it's not included in the parent entry.
        # (This is the standard we follow in other dictionary entries. In
        # the future, we can improve how we model sub-entries and make this
        # behavior a user preference.)
        xml.remove(child)

    # Yield the main entry.
    # (We yield the main element first to better support a potential use case
    # where we show in-order dictionary entries to the user.)
    key = make_key(xml)
    value = make_value(xml)
    yield key, value

    # Yield sub-entries (e.g. compounds) if any exist.
    for child in children:
        key = make_key(child)
        value = make_value(child)
        yield key, value


def iter_entries_as_xml(blobs: list[str]) -> Iterator[tuple[str, str]]:
    """Iterate over all XML entries from multiple blobs.

    :param blobs: list of XML strings, one per letter
    :yields: tuples of (standardized_key, value)
    """
    for blob in blobs:
        xml = ET.fromstring(blob)
        for entry in xml:
            yield from make_entries(entry)


def run():
    """Main function to fetch and process Apte Sanskrit-Hindi dictionary."""
    title = "आप्टे संस्कृत-हिन्दी कोश (1966)"

    print(f"Fetching {title} data from GitHub...")
    blobs = []
    for letter in LETTERS:
        url = URL_TEMPLATE.format(letter=letter)
        print(f"  - Loading {letter} ({url})")
        blob = fetch_text(url)
        blobs.append(blob)

    print(f"Processing {title} entries...")
    entries = iter_entries_as_xml(blobs)

    print(f"Writing {title} to {OUTPUT_PATH}...")
    write_dictionary_xml(OUTPUT_PATH, entries)

    print("Done.")
    return True


if __name__ == "__main__":
    run()
