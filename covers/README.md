# Truth and Logic / 事实与逻辑 — front covers

Two A4 front covers for the companion books:

| Cover | Book | English volume label |
| --- | --- | --- |
| `truth-and-logic_essays.*` | 《王孟源文集》 | ESSAYS |
| `truth-and-logic_interviews.*` | 《王孟源访谈》 | INTERVIEWS |

![The cover pair](truth-and-logic_set.png)

## Design idea

The covers are drawn as **proof sheets**. Facts are the given points; logic is the
construction that joins them; every conclusion becomes a new premise, and the
proof continues upward. A fine dot grid, a measured rule under the masthead, a
recursive proof pyramid and a vermilion `Q.E.D ?` all belong to that idea.

- **One system, two volumes.** The essay collection is printed on warm ivory with
  blue-black ink; the interview collection inverts the system into deep ink and
  cream. The recursive emblem, building blocks, rules, positions and scale are
  shared; only the palette is inverted.
- **The conjunction as a hinge.** In the vertical display title, **与** is set
  smaller and in vermilion, turning the word *and* into a visible logical joint.
  The title remains exactly `事实与逻辑`.
- **Recursive foundation pyramid.** The shared emblem is a Sierpinski proof
  pyramid. Filled squares mark the initial foundation of facts. Every triangle
  is an inference from its base to a vermilion logic tip. Each triangle is built
  so that its base spans the logic tips of the two triangles below: those tips
  *become* the new foundation, and the rule repeats at every smaller scale. The
  recursion is drawn three levels deep (27 logic tips); the final top tip carries
  the strongest mark. `FACTS` marks the initial foundation at the base. `LOGIC`
  sits at the left-middle, level with the main new foundation, because logic is
  itself part of the basis and not only the final tip. `Q.E.D ?` crowns the
  apex: the proof is the destination, but the question mark keeps it open—there
  is never a perfect proof. The 3D fractal pyramid is reduced here to its exact
  planar construction, so it sits inside the proof-sheet language instead of
  becoming a separate rendered object.
- **The series voice.** The Chinese display line is set vertically in a light
  Song face; the English theme is in a high-contrast Bodoni; catalogue details
  use restrained sans-serif capitals. `王孟源` signs the bottom of each cover.
- **Official book titles** stay at the top of each cover, with their English
  volume labels at the top right. The shared theme is the display title of the
  series; the footer carries the volume's Chinese label and content period.

The quote is taken from the 2014 essay
`【防空】【當前新聞】對MH17事件之分析`, converted to simplified Chinese:

> 从事实出发，以逻辑为导。

`FROM FACT, BY LOGIC.` is a compact English rendering of the same line.

The periods shown in the footers are the date ranges represented in the current
corpus: 2014–2026 for the essays and 2017–2026 for the interviews.

## Files

| File | Purpose |
| --- | --- |
| `truth-and-logic_essays.pdf` | A4 trim-size vector cover for 《王孟源文集》 |
| `truth-and-logic_interviews.pdf` | A4 trim-size vector cover for 《王孟源访谈》 |
| `truth-and-logic_essays.png` | 300 dpi preview |
| `truth-and-logic_interviews.png` | 300 dpi preview |
| `truth-and-logic_set.png` | Both covers as a presentation pair |
| `print/*-bleed.pdf` | Printer versions with 3 mm bleed and a 210 × 297 mm TrimBox |
| `source/*.svg` | Editable vector sources |
| `source/build_covers.py` | Generator for all of the above |
| `source/fonts/` | Bundled Bodoni Moda display instance and its OFL licence |

## Specifications

- Trim size: **210 × 297 mm** (A4), portrait.
- Bleed files: **216 × 303 mm** MediaBox, with TrimBox **210 × 297 mm** and
  BleedBox **216 × 303 mm**.
- PNG previews: 300 dpi, RGB.
- PDFs: vector, RGB, fonts embedded.
- Palette:
  - Essays: paper `#F3EFE4`, ink `#11181B`, vermilion `#B63528`.
  - Interviews: paper `#0E171A`, ink `#EDE7D8`, vermilion `#D44B36`.
- Type:
  - Noto Serif CJK SC Light / Regular — display title, book titles, quote, author.
  - Noto Sans CJK SC — footer labels.
  - Bodoni Moda, instanced as Bodoni Display — English kicker, dates, `Q.E.D ?`.
  - Lato — volume labels, quotation line, `FACTS` / `LOGIC` labels.

## Rebuild

From the repository root:

```bash
python covers/source/build_covers.py
```

Requirements: Python 3.10+, Pillow, pypdf, `rsvg-convert` (librsvg), `pdftoppm`
(poppler), and the system fonts Noto Serif CJK SC, Noto Sans CJK SC and Lato. The
bundled display font is discovered through a temporary fontconfig file, so it
does not need to be installed globally. The font software and its copyright
notice are in `source/fonts/`; the remaining fonts are SIL OFL families and are
embedded in the PDFs but not redistributed here.

These are **front-cover designs only**. The A4 PDFs are used as the first page of
the PDF editions, and the PNG previews are used as the EPUB covers. They can also
be used as the front panel of a separate jacket.
