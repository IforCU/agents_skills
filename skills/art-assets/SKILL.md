---
name: art-assets
description: "Create 2D art assets with a subscription image AI and scripted cleanup: game characters, motion frames, icons, effects, illustrations, tiles, and playable map data, with clean transparency and checks. For plain resizing use imagemagick. 게임 캐릭터와 동작, 아이콘, 일러스트, 타일과 맵 배경을 그려 투명 배경과 규격을 맞춘 에셋으로 만들 때 사용한다."
metadata:
  routing: "purpose=generate,process; target=sprite,tilemap,illustration; output=image,game-data"
---

# Art Assets

## When to use

Use to make 2D game characters, animation frames, icons, props, effects, illustrations, ground tiles, maps, and scrolling backgrounds, or to clean up pictures an image AI already drew. Use ImageMagick for plain resizing and conversion, OpenCV for measuring photos, Mermaid or Graphviz for diagrams, and HyperFrames for motion graphics.

Out of scope: video, 3D, sound, paid image APIs, and exports for engines other than Tiled.

## The split

The image AI draws. The script measures and fixes what can be measured. You look at the result.

- Do not ask the image AI for what it cannot hold: real transparency, an exact pixel size, a true pixel grid, seamless edges, or collision. Ask for a flat background and even light, and let the script do the rest.
- Do not draw art with code to replace a picture the user asked for, and do not repair a wrong pose with the script. Go back to the picture.
- `status: pass` means the measurements passed. It does not mean the art is right. Every report lists `not_proven`; check those by eye.

## Environment and approval

The script needs Python 3.11 or later with numpy, Pillow, and scipy. If one is missing, say so and ask before installing. Processing runs offline.

Making a picture sends the prompt and the reference pictures to the company behind the image AI and uses the user's subscription. A signed-in tool is not a permission. Before sending, tell the user:

- who receives it, how many pictures, what each one is for, and which reference files go along
- anything the plan lists under `also_sent`, such as the global `AGENTS.md` that the Codex CLI adds to every session
- that it counts against the subscription limit

Wait for a yes. One answer may cover a batch with a stated number of pictures. Ask again beyond that number, for a new receiver, or for a reference file that was not named. A failed attempt that produced a picture counts.

Never put secrets, personal data, or unpublished project details in a prompt. Do not send a photo of a person or someone else's art unless the user says it may be sent. Do not ask for an existing character, a brand, or a living artist's style unless the user holds the rights.

## Workflow

1. **Settle the spec.** Which assets, their size in pixels, the view (side, three-quarter, straight down), the style, and the engine. Take these from the project when it has art already. Pick sensible values for the rest and state them.
2. **Pick the background color.** `key-plan` with the design's colors, or with its picture once there is one.
3. **Draw the master.** One picture that fixes the character or style. Show it to the user and get it accepted before making anything from it.
4. **Derive everything else from the master.** Attach the accepted file as a reference each time. Words alone drift.
5. **Process** with the commands below. Keep every original picture and its prompt; all later fixes start there.
6. **Look** at `review.png` and the result itself. Send a bad picture back as an edit that changes one thing.
7. **Report** what was made, where it is, what was checked by script and by eye, how many pictures were used, and what remains unproven.

Read only what the task needs:

| Task | Reference |
| --- | --- |
| Any prompt, and what to do when a picture comes out wrong | [prompting](references/prompting.md) |
| Characters, motion frames, icons, pixel art, palettes | [sprites](references/sprites.md) |
| Ground tiles, maps, collision, Tiled, scrolling backgrounds | [maps](references/maps.md) |

## Get a picture

Take the first route that works:

| Order | Route | How |
| --- | --- | --- |
| 1 | An image tool built into the agent you run in | Attach the references, generate, and use the saved file. The approval rule applies here too |
| 2 | Codex CLI, signed in with ChatGPT | `generate`, below |
| 3 | Any other subscription (ChatGPT, Gemini, Grok, and so on) | `handoff` writes the prompt and numbered references to a folder. The user pastes them and gives back the picture |

```text
python scripts/art_assets.py generate --route codex --prompt-file walk.txt --reference master.png
python scripts/art_assets.py generate --route codex --prompt-file walk.txt --reference master.png --out art/walk --execute --approval-id <approval_id>
python scripts/art_assets.py handoff --prompt-file walk.txt --reference master.png --out art/handoff
```

The first line only prints the plan, with its `approval_id`, and starts nothing. Any change to the prompt, references, count, the program, or the files sent along gives a new ID, and the old one is refused with `PLAN_CHANGED`. `--count` makes up to 4 pictures of the same prompt.

One picture took about half a minute in tests, but each may take up to 5 minutes. Allow the call at least 5 minutes per picture, or run it in the background. If your shell stops it earlier, nothing is saved in `--out`, and a picture that was already drawn still counts.

## Process

Run from this skill's folder. Each command prints one JSON object, writes to a new folder (`--out`), and publishes nothing if a check fails. `--keep-failed` keeps the failed output for a look; its status stays `fail`. See `<command> --help` for all options.

| Need | Command |
| --- | --- |
| A background color the design does not use | `key-plan --colors "#1f7a7a,#e07a2c"` or `key-plan --image master.png` |
| One cutout | `cut --input a.png --layout still` |
| Icons or props from a sheet | `cut --input a.png --layout items --rows 3 --cols 3 --names lantern,key,... --size 96x96` |
| Animation frames from a sheet | `cut --input a.png --layout frames --rows 2 --cols 4 --height 160` |
| Real pixels from a drawing of pixel art | `pixelize --input a.png --colors 16` |
| Pixel art from other art | `cut --input a.png --layout still --height 48 --hard`, then `palette --input image.png --colors 16` |
| One palette for a set | `palette --input dir --colors 24` |
| Sprite sheet, timing, and preview | `clips --frames dir --spec walk.json` |
| A picture that repeats | `wrap --input a.png --axis xy` |
| Ground tiles from two materials | `tiles --material grass=g.png --material water=w.png --tile 64` |
| Test and draw a map, then export it | `map check --map map.json`, `map export --map map.json --format tiled` |
| Test scrolling layers | `parallax --spec layers.json` |

## Look

Open the pictures. Do not judge from the JSON.

- **Cutouts:** no background color in hair, gaps, or edges on the light and the dark ground; no holes where the design had that color; thin lines still there.
- **Sets:** the same face, clothes, colors, outline width, and light as the master. Nothing extra, nothing missing, no text or watermark.
- **Motion:** play `preview-<clip>.webp` or read the frames in order. The body does not slide or change size. In a walk the front leg changes between the two halves; `gait-<clip>.png` puts them above each other.
- **Pixel art:** compare `review.png` with the source, above all eyes, thin outlines, and small symbols.
- **Tiles and maps:** no visible seam or repeating spot; in `debug.png` red covers exactly what looks solid and green what looks walkable.

Show the user the finished pictures, not only the paths.

## When it stops

| Code or check | Next step |
| --- | --- |
| `BACKGROUND_NOT_FLAT` | The border is not one color. Name it with `--key`, or draw again with a plainer background sentence |
| `background_kept` | The picture has see-through parts already, so nothing was removed. Right for an icon that fills its picture; if a background is left, name its color with `--key` |
| `FAKE_TRANSPARENCY` | The checkerboard is painted. Draw again on a flat color |
| `opaque_key_pixels`, `enclosed_key_areas`, `key_tinted_pixels` | Background color is left, or the design uses it. If it belongs to the design, `--protect` that color; if not, draw again on another key |
| `touches_edge`, `merged_cells`, `empty_cell` | The figure is cut off, two figures touch, or a cell is empty. Draw again with more space |
| `nearly_empty_cell` | A cell holds only a few pixels. Fine for a last spark; if it is dust, skip the cell with `-` in `--names` or draw again |
| `UPSCALE`, `SOURCE_TOO_SMALL` | The picture is smaller than the asset. Draw fewer figures per sheet or lower the size |
| `NO_GRID`, `CELL_TOO_SMALL` | No readable pixel grid. Shrink the picture instead, or draw again with larger pixels |
| `seam_x`, `seam_y`, `seam_<material>`, `repeat_seam` | Add `--even-light` or a wider `--overlap`; if it stays, draw again with even light |
| `exit`, `exit_blocked`, `point`, `spawn_blocked` | The map cannot be played. Fix the data; `too narrow` means the gap needs widening |
| `AUTH_REQUIRED`, `RATE_LIMIT`, `NOT_INSTALLED`, `UNSUPPORTED_CLI` | Tell the user. Offer `handoff`. Do not install, sign in, or switch to an API key |
| `MODERATION` | Do not rephrase to get around it. Tell the user |
| `UNEXPECTED_TOOL`, `MULTIPLE_IMAGES`, `NO_IMAGE`, `TIMEOUT` | Read the message. A picture may exist and count; ask before another try |
| `BAD_OUTPUT`, `FILE_ERROR`, `TOO_LARGE` | A folder, a file, or the size is the problem, not the art. Read the message and choose another |
| `INTERNAL_ERROR` | A fault in the script. Tell the user, with the trace from standard error. Do not edit the script to get past it |

Do not loosen a check, raise `--allow-...` flags, or edit a report to get a pass. If a check is wrong for this picture, say why and show the picture.

Stop after two redraws of the same picture that fail the same way. Report what goes wrong and offer a choice: a simpler pose, a different route, or accepting the flaw.
