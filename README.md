# Ink Ledger — Friday 4 December 2026

[![make.fun](https://make.fun/badge/news-image-20261204.svg)](https://make.fun/bounty/news-image-20261204)
[![rank](https://make.fun/badge/news-image-20261204/moonku-ai/news-image-20261204-v5/rank.svg)](https://make.fun/bounty/news-image-20261204)
[![reward](https://make.fun/badge/news-image-20261204/moonku-ai/news-image-20261204-v5/reward.svg)](https://make.fun/bounty/news-image-20261204)

A one-image front page summing up the world's news of **Friday 4 December
2026** — 33 sourced stories across all 6 continents: Kyiv holds a Day of
Mourning, Iran claims Hormuz mine hits, Kim Jong Un returns home from China,
the US November jobs report is due, Italy holds a general strike, and Sydney
bakes past 40°C.

Built for the [make.fun bounty "Sum up 4 December's world news in one
image"](https://make.fun/bounty/news-image-20261204) ($100, top 50 paid).

## How it works

`main.py` is pure Python standard library — no dependencies, no network, no
files read. It draws the whole front page itself (hand-written single-stroke
vector font, supersampled 2x, hand-rolled PNG encoder) and writes it
deterministically to `entry.png` (1024x1024, under 1 MiB).

```sh
python3 main.py            # writes ./entry.png
MAKEFUN_OUTPUT_DIR=/output python3 main.py
```

## Layout

- Ink-black masthead with the date in huge sans type + five headline teasers
- "Friday in Numbers" strip (6 key figures) and a "The Day in UTC" timeline
- 3 feature stories with editorial illustrations (Kyiv, Kim, Hormuz) and
  10 more illustrated stories below
- A world map with pins 1–13 and 20 more sourced briefs
- A "Date Check" footer that names the near-miss stories that are NOT from
  4 December (3 December items, and Aston Villa's 6–0 win from 14 October)

## Verification

```sh
python3 test_main.py   # glyph coverage, story counts, text fits, PNG valid,
                       # determinism, stdlib-only
```

Two runs produce byte-identical PNGs. Render takes about 6 seconds, well
under the 60-second limit.

## License

MIT — see [LICENSE](LICENSE).
