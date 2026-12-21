#!/usr/bin/env python3
"""umalang: three esoteric languages, two words each.

    bakushin  BAKU / SHIN   sprint   (1200m)
    teio      TEI  / O      middle   (2000m)
    golshin   GOL  / SHIN   long     (3200m)

Every instruction is the first word followed by 0..7 copies of the second
word. The number of second words picks the opcode:

    BAKU                      +   increment cell
    BAKUSHIN                  -   decrement cell
    BAKUSHINSHIN              >   next cell
    BAKUSHINSHINSHIN          <   previous cell
    BAKU + 4 SHIN             .   print cell
    BAKU + 5 SHIN             [   jump past ] if cell is 0
    BAKU + 6 SHIN             ]   jump back to [ if cell is not 0
    BAKU + 7 SHIN             ,   read a byte

So the language is Brainfuck with a two-word, unary instruction set.
Words are case-insensitive and may be glued together or split by spaces,
newlines or punctuation. A word made only of the two tokens is code;
any other word is a comment.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile

OPS = "+-><.[],"

DIALECTS = {
    "bakushin": {
        "head": "BAKU", "tail": "SHIN", "ext": ".baku", "distance": "sprint, 1200m",
        "too_many": "Too many SHIN. Even Bakushin can't run faster than 7.",
        "orphan": "SHIN without BAKU. You have to start before you can BAKUSHIN.",
        "unmatched": "Unmatched bracket. Bakushin ran past the finish line.",
    },
    "teio": {
        "head": "TEI", "tail": "O", "ext": ".teio", "distance": "middle, 2000m",
        "too_many": "Too many O. Teio only goes up to seven.",
        "orphan": "O without TEI. It's TEIO, not O-TEI.",
        "unmatched": "Unmatched bracket. Not very Muteki of you.",
    },
    "golshin": {
        "head": "GOL", "tail": "SHIN", "ext": ".gol", "distance": "long, 3200m",
        "too_many": "Too many SHIN. Gold Ship wandered off the track.",
        "orphan": "SHIN without GOL. Gold Ship refuses to start the race.",
        "unmatched": "Unmatched bracket. Gold Ship dropkicked your loop.",
    },
}


class UmaError(Exception):
    pass


def tokenize(src, d):
    """Split source into head/tail tokens. Returns list of 'H'/'T'."""
    head, tail = d["head"], d["tail"]
    pat = re.compile("(?:%s|%s)+" % (head, tail))
    toks = []
    for word in re.findall(r"[A-Za-z]+", src):
        w = word.upper()
        if not pat.fullmatch(w):
            continue  # comment
        i = 0
        while i < len(w):
            if w.startswith(head, i):
                toks.append("H"); i += len(head)
            else:
                toks.append("T"); i += len(tail)
    return toks


def to_bf(src, dialect):
    d = DIALECTS[dialect]
    out, count, started = [], 0, False
    for t in tokenize(src, d):
        if t == "H":
            if started:
                out.append(OPS[count])
            started, count = True, 0
        else:
            if not started:
                raise UmaError(d["orphan"])
            count += 1
            if count > 7:
                raise UmaError(d["too_many"])
    if started:
        out.append(OPS[count])
    bf = "".join(out)
    depth = 0
    for c in bf:
        depth += (c == "[") - (c == "]")
        if depth < 0:
            break
    if depth != 0:
        raise UmaError(d["unmatched"])
    return bf


def from_bf(bf, dialect, width=64):
    """Turn Brainfuck into dialect source, wrapped at roughly `width` chars."""
    d = DIALECTS[dialect]
    words = [d["head"] + d["tail"] * OPS.index(c) for c in bf if c in OPS]
    lines, line = [], ""
    for w in words:
        if line and len(line) + 1 + len(w) > width:
            lines.append(line); line = w
        else:
            line = (line + " " + w) if line else w
    if line:
        lines.append(line)
    return "\n".join(lines) + "\n"


def run_bf(bf, stdin=b"", max_steps=50_000_000):
    jump, stack = {}, []
    for i, c in enumerate(bf):
        if c == "[":
            stack.append(i)
        elif c == "]":
            j = stack.pop(); jump[i] = j; jump[j] = i
    tape, p, ip, out, inp, steps = [0] * 30000, 0, 0, bytearray(), list(stdin), 0
    while ip < len(bf):
        c = bf[ip]
        if c == "+": tape[p] = (tape[p] + 1) & 255
        elif c == "-": tape[p] = (tape[p] - 1) & 255
        elif c == ">": p += 1
        elif c == "<": p -= 1
        elif c == ".": out.append(tape[p])
        elif c == ",": tape[p] = inp.pop(0) if inp else 0
        elif c == "[" and tape[p] == 0: ip = jump[ip]
        elif c == "]" and tape[p] != 0: ip = jump[ip]
        ip += 1; steps += 1
        if steps > max_steps:
            raise UmaError("Out of stamina (step limit reached).")
    return bytes(out)


def to_c(bf):
    body = {"+": "++*p;", "-": "--*p;", ">": "++p;", "<": "--p;",
            ".": "putchar(*p);", ",": "*p = getchar();",
            "[": "while (*p) {", "]": "}"}
    lines = ["#include <stdio.h>", "unsigned char tape[30000];",
             "int main(void) {", "    unsigned char *p = tape;"]
    depth = 1
    for c in bf:
        if c == "]":
            depth -= 1
        lines.append("    " * depth + body[c])
        if c == "[":
            depth += 1
    lines += ["    return 0;", "}"]
    return "\n".join(lines) + "\n"


def bf_for_text(text):
    """Small Brainfuck program that prints `text` (two-cell multiply loops)."""
    out, cur = [], 0
    for ch in text.encode():
        diff = ch - cur
        best = ("+" if diff > 0 else "-") * abs(diff)
        for a in range(2, 16):
            q, r = divmod(abs(diff), a)
            if q < 2:
                continue
            sign = "+" if diff > 0 else "-"
            rs = ("+" if (diff > 0) == (r >= 0) else "-") * abs(r)
            cand = ">" + "+" * a + "[<" + sign * q + ">-]<" + sign * r
            if len(cand) < len(best):
                best = cand
        out.append(best + ".")
        cur = ch
    return "".join(out)


def main(argv=None, dialect=None):
    ap = argparse.ArgumentParser(prog=dialect or "umalang",
                                 description="Two words. One Turing machine.")
    if dialect is None:
        ap.add_argument("dialect", choices=sorted(DIALECTS))
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="interpret a program"); r.add_argument("file")
    b = sub.add_parser("build", help="compile to a native binary via C")
    b.add_argument("file"); b.add_argument("-o", "--output")
    b.add_argument("--emit-c", action="store_true", help="write C source only")
    g = sub.add_parser("gen", help="write a program that prints TEXT")
    g.add_argument("text"); g.add_argument("-w", "--width", type=int, default=64)
    f = sub.add_parser("from-bf", help="translate Brainfuck source")
    f.add_argument("file")
    args = ap.parse_args(argv)
    dialect = dialect or args.dialect
    try:
        if args.cmd == "gen":
            sys.stdout.write(from_bf(bf_for_text(args.text), dialect, args.width)); return 0
        src = open(args.file, encoding="utf-8").read()
        if args.cmd == "from-bf":
            sys.stdout.write(from_bf(src, dialect)); return 0
        bf = to_bf(src, dialect)
        if args.cmd == "run":
            sys.stdout.buffer.write(run_bf(bf, sys.stdin.buffer.read() if ("," in bf) else b""))
            return 0
        out = args.output or os.path.splitext(os.path.basename(args.file))[0]
        csrc = to_c(bf)
        if args.emit_c:
            open(out + ".c", "w").write(csrc); return 0
        cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
        if not cc:
            raise UmaError("No C compiler found. Try --emit-c.")
        with tempfile.NamedTemporaryFile("w", suffix=".c", delete=False) as tf:
            tf.write(csrc)
        subprocess.run([cc, "-O2", "-o", out, tf.name], check=True)
        os.unlink(tf.name)
        return 0
    except UmaError as e:
        print(f"{dialect}: error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
