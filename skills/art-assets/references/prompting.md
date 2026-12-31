# Prompting

Write the prompt to a UTF-8 file, in English unless the picture must hold other text. Use short labelled lines. Say what is there and where; leave out praise words such as "beautiful" or "4K".

The sentences below worked on real pictures. Keep their structure and swap the content.

## Background sentence

`key-plan` prints a `prompt` line for the color it picks. End every prompt with it:

```text
Background: solid flat pure magenta #FF00FF everywhere outside the subject, no shadow, no ground, no glow on the background.
```

- The result is never exactly that color. The script measures the real one.
- If the subject has gaps or loose parts, add "also inside open gaps and between separate parts".
- A design with pink or purple needs green or blue. `key-plan` tells you.
- For fire, sparks, and light beams, ask for "pure black #000000 background, the glow fades to black" and cut with `--key glow`. Not for smoke, which does not shine.
- For a full scene with no cutout, leave the sentence out and use `--key none`.

## Master

```text
Asset: one full-body 2D game character, the design master that later animation frames are derived from.
Subject: a young lantern keeper. Short dark brown hair, teal knee-length coat with two brass buttons, orange scarf, dark grey trousers, brown boots, a small brass lantern held in the left hand at hip height.
View: three-quarter side view facing right, standing relaxed, both feet flat on the same ground line, arms slightly away from the body so the silhouette is readable.
Style: clean hand-painted 2D game art, crisp dark outline of even width, flat colors with one soft shadow tone, no texture noise.
Framing: exactly one figure, centered, entire body visible with empty margin on every side, figure height about 80 percent of the image.
<background sentence>
Do not add text, labels, borders, watermarks, extra props, or a second figure.
```

Name countable details ("two brass buttons"). You compare later pictures against them.

## Sheet of motion frames

Attach the master. A sheet keeps size and style steadier than separate pictures. Eight figures per picture is a good upper limit; use two sheets for more.

```text
Asset: a walk cycle sprite sheet of the exact character in the attached reference image.
Layout: 8 poses in a grid of 4 columns and 2 rows, read left to right, then top to bottom. All cells have the same size. One full figure per cell, centered in its cell, with clear empty background between figures. Nothing crosses from one cell into another. Do not draw grid lines, borders, numbers, or labels.
Identity: keep the reference exactly: <list the countable details>, outline width, and colors.
Camera: the same three-quarter side view facing right in every cell, the same figure size, the feet on the same ground line within each row.
Motion: <one line per pose: which limb is where, and the height of the body>
<background sentence>
```

**Legs.** The usual failure of a walk or run is that the same leg leads in both halves. Make the legs tell apart: "the leg on the viewer's side has the normal trouser color, the other leg is clearly darker, as if in shade". Then name each pose by near leg and far leg. If a half is wrong, use the edit below instead of a new sheet.

For an attack, name the phases: ready, wind-up, strike, follow-through, recover. For a jump, say that the feet leave the ground line and by how much.

## Edit

The best tool for a flaw. Attach the flawed picture, and say first what stays.

```text
Edit the attached sprite sheet. Change only the legs in the lower row; keep everything else exactly as it is: layout, cell positions, figure size, faces, coats, scarves, arms, lanterns, upper row, outline width, colors, and the magenta background.
What is wrong now: in both rows the same leg is in front. In a walk the legs must swap in the second half.
Lower row, corrected: the far leg (dark) is the one stepping forward to the right, and the near leg (normal colors) is behind to the left and drawn in front of the dark leg where they overlap.
```

Change one thing per edit. Compare the rest with the old picture afterwards; edits sometimes move other parts.

## Sheet of icons or props

```text
Asset: a sheet of 9 separate game inventory icons in a grid of 3 columns and 3 rows. All cells have the same size. One object per cell, centered, filling about 70 percent of its cell, with clear empty background around it. Nothing touches or crosses into another cell. Do not draw grid lines, frames, plates, numbers, or labels.
Objects, left to right, top to bottom: 1 a brass lantern, 2 a round glass bottle with green liquid and a cork, ...
Style: <as in the master>, light from the upper left. The same outline width and detail level for every object.
<background sentence>
```

Props that stand on a map need the map's view: "seen from a high three-quarter angle, standing upright".

## Pixel art

```text
Style: true low resolution pixel art, as if drawn on a canvas about 48 pixels high and enlarged: large square pixels of one equal size on one regular grid, hard edges, no anti-aliasing, no gradients, no blur, at most 16 colors, one pixel wide dark outline.
```

The answer looks like pixel art but its grid is uneven. `pixelize` reads the grid. Expect a sprite somewhat taller than you asked; the picture sets the size.

## Ground material

```text
Asset: a ground material for a top-down 2D game map: short meadow grass.
View: straight down, flat, filling the whole image edge to edge with the same material. No horizon, no objects, no path, no border, no vignette, no text.
Look: hand-painted 2D game art, medium green with small tufts and a few slightly lighter and darker blades, low contrast, evenly spread detail with no large patches and no single feature that stands out. Even light over the whole image, no shadow from one side.
```

No background sentence. Draw one material per picture, never the border between two; `tiles` makes the border.

## Background layer

```text
Asset: one middle layer of a side-scrolling 2D game background: a wide row of rolling forest hills.
View: straight from the side, wide landscape image. The hills run over the full width and reach the left, right, and bottom edges. The top line of the hills stays between 40 and 60 percent of the image height and has about the same height at the left and right edges.
Look: <colors, silhouette, no outline>, no characters, no buildings, no text.
Background: everything above the hills is solid flat pure magenta #FF00FF, no sky, no clouds, no glow, no fog over the magenta.
```

## Illustration

Say where it will be used, the palette, and the empty space around it. Leave text out of the picture and set it in the app or slide.

## When a picture comes out wrong

| Problem | Change |
| --- | --- |
| The character looks like someone else | Attach the master, not a derived picture. List the details again |
| Size or style drifts between frames | Fewer frames per sheet, all in one picture |
| Figures touch or are cut off | Fewer figures, "with clear empty background between figures" |
| Shadow or glow on the background | Repeat "no shadow, no ground, no glow on the background" as the last line |
| Too much detail for a small asset | "flat colors with one soft shadow tone, no texture noise"; draw it larger only if the detail matters |
| Text, borders, or numbers appear | "Do not draw grid lines, borders, numbers, or labels" in the layout line |
