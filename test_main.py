#!/usr/bin/env python3
"""Tests for news-image-20261204 v5. Run: python3 test_main.py"""
import ast
import hashlib
import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import main as M

FAILURES = []


def check(name, ok, extra=""):
    print(("PASS " if ok else "FAIL ") + name + (" " + str(extra) if extra else ""))
    if not ok:
        FAILURES.append(name)


def all_text():
    texts = ["Friday 4 December 2026", "THE WORLD IN ONE DAY",
             "33 SOURCED STORIES " + M.MID + " ALL 6 CONTINENTS " + M.MID
             + " ALL TIMES UTC",
             "Kyiv mourns " + M.MID + " Hormuz mine claim " + M.MID
             + " Kim returns " + M.MID + " US jobs due " + M.MID
             + " Italy strike " + M.MID + " Sydney 40" + M.DEG + "C+",
             "FRIDAY", "IN NUMBERS", "WHERE IT HAPPENED", "PINS 1-13",
             "AND ALSO " + M.EM + " 20 MORE SOURCED BRIEFS",
             "DATE CHECK " + M.EM + " NOT 4 DECEMBER, LEFT OUT",
             M.DATECHECK_L1, M.DATECHECK_L2, M.CREDIT]
    for num, k, h, b, s, badge, _c, _a in M.FEATURES + M.MEDIUM:
        texts += [k, h, b, s, badge, str(num)]
    for num, l1, l2 in M.ALSO_ON:
        texts += [l1, l2]
    for num, l1, l2 in M.NUMBERS:
        texts += [num, l1, l2]
    for t, lab in M.TIMELINE:
        texts += [t, lab]
    return texts


def test_glyph_coverage():
    missing = set()
    for t in all_text():
        for ch in t:
            if ch not in M.FONT:
                missing.add(repr(ch))
    check("glyph coverage", not missing, "missing=%s" % sorted(missing))


def test_counts():
    check("13 scenes", len(M.FEATURES) + len(M.MEDIUM) == 13)
    check("20 also-on", len(M.ALSO_ON) == 20)
    check("33 stories total",
          len(M.FEATURES) + len(M.MEDIUM) + len(M.ALSO_ON) == 33)
    nums = [n for n, _, _ in M.ALSO_ON]
    check("also-on numbered 14-33", nums == list(range(14, 34)), nums)
    pins = [p[0] for p in M.PINS]
    check("13 map pins", pins == list(range(1, 14)), pins)
    check("6 numbers cells", len(M.NUMBERS) == 6)
    check("6 timeline moments", len(M.TIMELINE) == 6)


def test_wrap_fits():
    bad = []
    for num, k, h, b, s, badge, _c, _a in M.FEATURES:
        if len(M.wrap(h, 320, 14)) > 3:
            bad.append("feat-head-%d" % num)
        if len(M.wrap(b, 320, 10.5)) > 2:
            bad.append("feat-body-%d" % num)
        if M.text_w(badge, 8.5, 0.2) + 12 > 150:
            bad.append("feat-badge-%d" % num)
    for num, k, h, b, s, badge, _c, _a in M.MEDIUM:
        if len(M.wrap(h, 187, 11.5)) > 3:
            bad.append("med-head-%d" % num)
        if len(M.wrap(b, 187, 9)) > 2:
            bad.append("med-body-%d" % num)
    for num, l1, l2 in M.ALSO_ON:
        if M.text_w(l1, 8) > 286 or M.text_w(l2, 8) > 286:
            bad.append("also-%d" % num)
    if M.text_w("Friday 4 December 2026", 49, 0.1) > 968:
        bad.append("masthead-title")
    if M.text_w(M.CREDIT, 8) > 996:
        bad.append("credit")
    if M.text_w(M.DATECHECK_L1, 8.5) > 968 or M.text_w(M.DATECHECK_L2, 8.5) > 968:
        bad.append("datecheck")
    for num, l1, l2 in M.NUMBERS:
        if M.text_w(num, 18) > 147 or M.text_w(l1, 8) > 147 or M.text_w(l2, 8) > 147:
            bad.append("numbers-%s" % num)
    for t, lab in M.TIMELINE:
        if M.text_w(t, 10) + 6 + M.text_w(lab, 10) + 8 > 166:
            bad.append("timeline-%s" % t)
    check("all text fits its box", not bad, bad)


def test_png_valid():
    img = M.build()
    data = M.png_bytes(img)
    check("PNG signature", data[:8] == b"\x89PNG\r\n\x1a\n")
    check("PNG 1024x1024",
          struct.unpack(">II", data[16:24]) == (1024, 1024))
    check("PNG <= 1 MiB", len(data) <= 1048576, "%d bytes" % len(data))
    # decode IDAT and check CRCs / filter bytes
    pos = 8
    idat = b""
    ok = True
    while pos < len(data):
        ln = struct.unpack(">I", data[pos:pos + 4])[0]
        typ = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + ln]
        crc = struct.unpack(">I", data[pos + 8 + ln:pos + 12 + ln])[0]
        if zlib.crc32(typ + body) & 0xFFFFFFFF != crc:
            ok = False
        if typ == b"IDAT":
            idat += body
        pos += 12 + ln
    raw = zlib.decompress(idat)
    check("PNG chunks CRC ok + IDAT decodes", ok and len(raw) == 1024 * (1 + 1024 * 3))
    check("PNG filter bytes all 0", all(raw[y * 3073] == 0 for y in range(1024)))


def test_determinism():
    a = M.png_bytes(M.build())
    b = M.png_bytes(M.build())
    check("deterministic 2 runs",
          hashlib.sha256(a).hexdigest() == hashlib.sha256(b).hexdigest(),
          hashlib.sha256(a).hexdigest()[:16])


def test_stdlib_only():
    tree = ast.parse(open(os.path.join(os.path.dirname(__file__),
                                       "main.py")).read())
    mods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            mods.add(node.module.split(".")[0])
    allowed = {"os", "struct", "sys", "zlib", "math"}
    check("stdlib-only imports", mods <= allowed, sorted(mods))


def test_no_missing_glyph_render():
    # every char in content renders (no KeyError / silent skip)
    try:
        M.build()
        check("build renders without error", True)
    except Exception as e:  # noqa
        check("build renders without error", False, repr(e))


if __name__ == "__main__":
    test_glyph_coverage()
    test_counts()
    test_wrap_fits()
    test_png_valid()
    test_determinism()
    test_stdlib_only()
    test_no_missing_glyph_render()
    print("---")
    if FAILURES:
        print("FAILURES: %d %s" % (len(FAILURES), FAILURES))
        sys.exit(1)
    print("ALL TESTS PASSED")
