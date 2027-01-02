"""_folded_with_map works a run of characters at a time (owner, 02/01/2027); it must give what going one character at a time gave."""

import random
import sys

from investment_agent.market.filings import _fold, _folded_with_map


def one_at_a_time(text):
    out, where = [], []
    for i, ch in enumerate(text):
        if ch.isspace():
            if out and out[-1] == " ":
                continue
            out.append(" ")
        else:
            out.append(_fold(ch))
        where.append(i)
    return "".join(out), where


def test_the_same_text_and_places_as_one_character_at_a_time():
    every = "".join(chr(c) for c in range(sys.maxunicode + 1) if not 0xD800 <= c <= 0xDFFF and c < 0x30000)
    assert _folded_with_map(every) == one_at_a_time(every)
    pick = random.Random(1)
    for _ in range(300):
        text = "".join(pick.choice(" \n\t\u00a0\u3000Ýý kiếnĐđỐ1.,") for _ in range(pick.randrange(60)))
        assert _folded_with_map(text) == one_at_a_time(text)


def test_an_accent_then_spaces():
    assert _folded_with_map("  Ý \n kiến") == (" y kien", [0, 2, 3, 6, 7, 8, 9])
