# umalang

Three languages. Two words each. Sorted by race distance, just like the song.

![umalang short](media/preview.gif)

| language   | words         | distance      | file    |
|------------|---------------|---------------|---------|
| `bakushin` | `BAKU` `SHIN` | sprint, 1200m | `.baku` |
| `teio`     | `TEI` `O`     | middle, 2000m | `.teio` |
| `golshin`  | `GOL` `SHIN`  | long, 3200m   | `.gol`  |

## How it works

An instruction is the first word followed by 0 to 7 copies of the second
word. How many second words you add picks the instruction:

| bakushin          | teio          | golshin          | does                |
|-------------------|---------------|------------------|---------------------|
| `BAKU`            | `TEI`         | `GOL`            | `+` add 1 to cell   |
| `BAKUSHIN`        | `TEIO`        | `GOLSHIN`        | `-` subtract 1      |
| `BAKUSHINSHIN`    | `TEIOO`       | `GOLSHINSHIN`    | `>` next cell       |
| `BAKU` + 3 `SHIN` | `TEI` + 3 `O` | `GOL` + 3 `SHIN` | `<` previous cell   |
| `BAKU` + 4 `SHIN` | `TEI` + 4 `O` | `GOL` + 4 `SHIN` | `.` print cell      |
| `BAKU` + 5 `SHIN` | `TEI` + 5 `O` | `GOL` + 5 `SHIN` | `[` loop start      |
| `BAKU` + 6 `SHIN` | `TEI` + 6 `O` | `GOL` + 6 `SHIN` | `]` loop end        |
| `BAKU` + 7 `SHIN` | `TEI` + 7 `O` | `GOL` + 7 `SHIN` | `,` read a byte     |

So each language is Brainfuck with a two-word, unary instruction set, and
therefore Turing complete. Words are case-insensitive and can be glued
together (`BAKUSHINSHIN`) or split (`BAKU SHIN SHIN`). Any word that is not
made only of the two tokens is a comment.

## Usage

```sh
./bakushin run examples/hello.baku          # interpret
./teio build examples/hello.teio -o hello   # compile to a native binary via C (needs cc)
./golshin gen "Gold Ship" > name.gol        # write a program that prints a string
./bakushin from-bf program.bf               # translate Brainfuck
```

Errors stay in character:

```
$ echo "SHIN BAKU" > x.baku && ./bakushin run x.baku
bakushin: error: SHIN without BAKU. You have to start before you can BAKUSHIN.
```

Needs Python 3.8+. No dependencies.
