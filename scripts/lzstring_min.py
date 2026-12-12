"""Minimal lz-string decoders, stdlib only.

SudokuPad serves each puzzle as a short maker prefix (`scl…`, `fpuz…`) followed
by an lz-string body — sometimes base64, sometimes the URI-safe alphabet, a few
old ones uncompressed. The payload carries the puzzle's stored solution when the
setter left one, so the scraper has to decode it.

This is a port of lz-string 1.4.4 (`_decompress`) with no external deps, so
scrape.py still runs on a bare GitHub Actions runner.
"""

from __future__ import annotations

import urllib.parse

_ALPHABETS = {
    "base64": "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/=",
    "uri": "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+-$",
}
_REVERSE = {name: {c: i for i, c in enumerate(chars)} for name, chars in _ALPHABETS.items()}


def decompress(data: str, alphabet: str = "base64") -> str | None:
    """Decode an lz-string stream; None when the stream is malformed."""
    values = _REVERSE[alphabet]
    length = len(data)
    pos = 0

    def next_char() -> int:
        nonlocal pos
        val = values.get(data[pos], 0) if pos < length else 0
        pos += 1
        return val

    dictionary: dict[int, str] = {0: "\0", 1: "\x01", 2: "\x02"}
    state = {"val": next_char(), "pos": 32}

    def read_bits(n: int) -> int:
        bits = 0
        power = 1
        maxpower = 1 << n
        while power != maxpower:
            resb = state["val"] & state["pos"]
            state["pos"] >>= 1
            if state["pos"] == 0:
                state["pos"] = 32
                state["val"] = next_char()
            bits |= (1 if resb > 0 else 0) * power
            power <<= 1
        return bits

    try:
        nxt = read_bits(2)
        if nxt == 0:
            c = chr(read_bits(8))
        elif nxt == 1:
            c = chr(read_bits(16))
        else:
            return ""

        dictionary[3] = c
        w = c
        out = [c]
        enlarge_in = 4
        dict_size = 4
        num_bits = 3

        while True:
            if pos > length:
                return None
            code = read_bits(num_bits)
            if code == 0:
                dictionary[dict_size] = chr(read_bits(8))
                dict_size += 1
                code = dict_size - 1
                enlarge_in -= 1
            elif code == 1:
                dictionary[dict_size] = chr(read_bits(16))
                dict_size += 1
                code = dict_size - 1
                enlarge_in -= 1
            elif code == 2:
                return "".join(out)

            if enlarge_in == 0:
                enlarge_in = 1 << num_bits
                num_bits += 1

            if code in dictionary:
                entry = dictionary[code]
            elif code == dict_size:
                entry = w + w[0]
            else:
                return None

            out.append(entry)
            dictionary[dict_size] = w + entry[0]
            dict_size += 1
            enlarge_in -= 1
            w = entry

            if enlarge_in == 0:
                enlarge_in = 1 << num_bits
                num_bits += 1
    except (IndexError, KeyError):
        return None


def decompress_from_base64(data: str) -> str | None:
    return decompress(data, "base64")


def decompress_from_encoded_uri_component(data: str) -> str | None:
    # lz-string's URI variant encodes ' + ' as a space before base-conversion.
    return decompress(data.replace(" ", "+"), "uri")


def decode_payload(raw: str) -> str | None:
    """Decode a SudokuPad puzzle payload into its object source.

    The wrapper prefix is not stable (`scl…` for Sudoku Maker payloads, `fpuz…`
    for SudokuPad's own, some are bare JSON), and the body may be base64 or
    percent-encoded URI-safe lz-string. Rather than hard-code any of that, try
    each candidate and keep the first one that decodes to something object-like.
    """
    if not raw:
        return None
    text = raw.strip()
    if text[:1] in ("{", "["):
        return text

    candidates = [(text, "base64")]
    unquoted = urllib.parse.unquote(text)
    if unquoted != text:
        candidates.append((unquoted, "base64"))
        candidates.append((unquoted, "uri"))
    for skip in range(1, 7):
        candidates.append((text[skip:], "base64"))
        if unquoted != text:
            candidates.append((unquoted[skip:], "base64"))
            candidates.append((unquoted[skip:], "uri"))

    for body, alphabet in candidates:
        if not body:
            continue
        out = decompress(body, alphabet)
        if out and out.lstrip()[:1] in ("{", "["):
            return out
    return None
