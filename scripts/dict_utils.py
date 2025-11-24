#!/usr/bin/env python3
"""Shared utilities for dictionary processing scripts."""

import hashlib
import io
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import requests


# Cache directory for downloaded files
PROJECT_DIR = Path(__file__).parent.parent
CACHE_DIR = PROJECT_DIR / "data" / "download-cache"


def fetch_text(url: str, read_from_cache: bool = True) -> str:
    """Fetch text data against a simple cache.

    In production, we don't need the cache at all. But during development, it's
    useful to use a cache so that we can iterate on the end-to-end setup without
    waiting on network overhead.

    :param url: the URL to fetch.
    :param read_from_cache: if true, check the cache before fetching over the
        network.
    """
    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    code = hashlib.sha256(url.encode()).hexdigest()
    path = CACHE_DIR / code

    if path.exists() and read_from_cache:
        return path.read_text()

    resp = requests.get(url)
    # When the response headers don't specify any encoding, `resp.text` decodes
    # the response as if it is in ISO-8859-1 encoding (following RFC 2616).
    # This is usually incorrect, so we need to set `resp.encoding` to the
    # actual encoding (guessed using `chardet`).
    resp.encoding = resp.apparent_encoding
    path.write_text(resp.text)
    return resp.text


def fetch_bytes(url: str, read_from_cache: bool = True) -> bytes:
    """Fetch binary data against a simple cache.

    In production, we don't need the cache at all. But during development, it's
    useful to use a cache so that we can iterate on the end-to-end setup without
    waiting on network overhead.

    :param url: the URL to fetch.
    :param read_from_cache: if true, check the cache before fetching over the
        network.
    """
    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    code = hashlib.sha256(url.encode()).hexdigest()
    path = CACHE_DIR / code

    if path.exists() and read_from_cache:
        return path.read_bytes()

    resp = requests.get(url)
    path.write_bytes(resp.content)
    return resp.content


def unzip_and_read(zip_bytes: bytes, filepath: str) -> bytes:
    """Open a ZIP archive and read data from one of its files.

    :param zip_bytes: the ZIP file payload
    :param filepath: the filepath within the ZIP file that we should read
    """
    with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as ref:
        with ref.open(filepath) as f:
            return f.read()


def standardize_key(s: str) -> str:
    """Standardize the dictionary lookup key.

    Different dictionary authors follow different conventions when writing Sanskrit
    words. This function standardizes these conventions so that users have a better
    lookup experience.

    Right now, the only standardization we apply is to convert an anusvāra followed
    by a consonant to its appropriate parasavarṇa ("similar to the following") sound.

    :param s: the key to standardize.
    :return: a standardized key
    """
    buf = list(s)
    # Always apply parasavaraNatva.
    for m in re.finditer("(M)(.)", s):
        anusvara_index = m.span(1)[0]
        consonant = m.group(2)

        res = "M"
        if consonant in "kKgGN":
            res = "N"
        if consonant in "cCjJY":
            res = "Y"
        if consonant in "wWqQR":
            res = "R"
        if consonant in "tTdDn":
            res = "n"
        if consonant in "pPbBm":
            res = "m"
        buf[anusvara_index] = res
    return "".join(buf)


def iter_entries_as_xml(blob: bytes):
    """Iterate over CDSL-style dictionary XML.

    :param blob: the XML blob as bytes
    :yields: tuples of (key, xml_element)
    """
    tag_str = (
        "H1 H1A H1B H1C H1E H2 H2A H2B H2C H2E H3 H3A H3B H3C H3E H4 H4A H4B H4C H4E"
    )
    allowed_tags = set(tag_str.split())

    for _, elem in ET.iterparse(io.BytesIO(blob), events=["end"]):
        if elem.tag not in allowed_tags:
            continue

        # NOTE: `key` is not unique.
        key = None
        for child in elem.iter():
            if child.tag == "key1":
                key = child.text
                break
        yield key, elem

        elem.clear()


def iter_entries_as_strings(blob: bytes):
    """Iterate over CDSL-style dictionary XML and return entries as strings.

    :param blob: the XML blob as bytes
    :yields: tuples of (key, value) where value is XML as a UTF-8 string
    """
    for key, elem in iter_entries_as_xml(blob):
        # Convert XML element to string
        value = ET.tostring(elem, encoding="unicode")

        assert key and value
        assert len(value) > 50, value
        yield key, value


def write_dictionary_xml(output_path: Path, entries):
    """Write dictionary entries to an XML file.

    :param output_path: the path where the XML file should be written
    :param entries: an iterable of (key, value) tuples
    """
    # Create output directory if it doesn't exist
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        f.write("<dictionary>\n")

        for key, value in entries:
            f.write("  <entry>\n")
            # Escape XML special characters in key
            key_escaped = (
                key.replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace('"', "&quot;")
                .replace("'", "&apos;")
            )
            f.write(f"    <key>{key_escaped}</key>\n")
            f.write(f"    <value>{value}</value>\n")
            f.write("  </entry>\n")

        f.write("</dictionary>\n")
