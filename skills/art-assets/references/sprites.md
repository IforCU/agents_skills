# Sprites

## Cut

The background is removed once for the whole picture, then the parts are sorted into cells. A part belongs whole to the cell that holds most of it, so a sword that pokes over the line is not cut.

| Layout | Scale | Output |
| --- | --- | --- |
| `still` | 1, or `--height`, `--size` | `image.png` |
| `items` | One scale for the whole sheet, so a key stays smaller than a shield. `--scale-each --size 64x64` fits each one instead, for inventory icons | `items/<name>.png`, `items.json` with the ground point and a suggested footprint |
| `frames` | One scale and one canvas for all frames | `frames/000.png` and up; `anchor` and `shift` in `report.json` |

- `--height` is the height of the figure, `--size` the whole canvas. For frames, the height is that of `--rest-frame`, or the median frame.
- `--names a,b,-` skips a cell with `-`.
- Edges are solved, not guessed: fringes lose the background color. `--hard` gives fully opaque or fully transparent edges.
- A picture that is see-through anywhere is taken as already cut out and keeps its colors. To remove a background from it anyway, name the color: `--key magenta`. Parts that were see-through before keep their opacity.
- An app icon that fills its picture touches the edge on purpose. That is the one case for `--allow-edge-touch` on a single figure.
- Specks under 6 pixels are dropped as noise only if they are faint. An opaque spark of two pixels stays.
- Shrinking a large picture gives the cleanest edges. Enlarging is refused without `--allow-upscale`.
- Limits: a one-pixel outline in the source keeps an opacity error of about 0.2, and JPEG or blurry sources 0.07 to 0.15. Ask for thicker outlines or a larger figure.

## Frames that hold still

Fitting each frame to its box erases the drawn motion and makes the body pump. `cut` moves frames by whole pixels only.

| Motion | `--lock` |
| --- | --- |
| Walk, run, idle, attack on the spot | `xy` (default): feet on one ground line, body over the reference frame |
| Jump, fall, bounce | `x`: keeps the height above the ground |
| Dash or lunge that the art itself moves | `y` |
| Effects, or a sheet that is already registered | `none` |

`vertical_motion_removed` means a jump was flattened: use `--lock x`. `height_varies` means the figure changes size or crouches; look which. If only one frame is off, edit that frame instead of changing the lock for all.

Frames from several sheets need the same scale. Give each the same `--height` with a `--rest-frame` that shows the same standing pose, and compare them side by side.

## Pixel art

- **Read a drawn grid:** `pixelize --input robot.png --colors 16`. It measures the cells, follows them where parts sit off the grid, and gives one pixel per cell in `sprite.png`. `preview.png` is the enlarged view.
- **Redraw other art:** `--height 48` picks the most common palette color of each cell. Thin outlines disappear, so this suits simple shapes. `cut --height 48 --hard` followed by `palette` keeps them. Drawing pixel art in the first place looks better.
- `unclear_cells` lists cells that held two colors, where one was dropped. Compare them with the source and fix them by hand if they matter.
- Parts that sit almost half a cell apart can lose or double a column without a warning. If the sprite looks squeezed somewhere, try `--cell` with the size you measure in the source, or draw again.
- In an engine, use whole-number scaling and nearest-neighbor filtering.

**Motion in pixel art.** Two ways, both tested on real sheets:

- *From a sheet drawn as pixel art:* read the whole sheet, then cut the small result. Do not add `--height`; it is already at its final size.

  ```text
  python scripts/art_assets.py pixelize --input sheet.png --palette master/palette.json --out art/grid
  python scripts/art_assets.py cut --input art/grid/sprite.png --layout frames --rows 2 --cols 2 --out art/walk
  ```

- *From a normal sheet:* shrink while cutting, then limit the colors. This keeps thin lines better than `pixelize --height`.

  ```text
  python scripts/art_assets.py cut --input sheet.png --layout frames --rows 2 --cols 4 --height 64 --hard --out art/small
  python scripts/art_assets.py palette --input art/small/frames --colors 16 --sequence cycle --out art/walk
  ```

  The frames are then in `art/walk/images`. A muted color such as dark grey can turn brown in a small palette; `--reserve` it.

Put at most four figures on a pixel art sheet. The more figures, the smaller each drawn pixel, and small eyes and symbols change from frame to frame. Compare them, and correct single pixels by hand.

## One palette for a set

`palette --input dir --colors 24` builds one palette from all pictures. Later assets join with `--palette palette.json`. `--reserve "#e07a2c"` keeps a color that covers few pixels, such as an eye or a team color. For frames, add `--sequence cycle` or `once` so that a surface does not flicker between two close colors.

## Clips

```json
{
  "tick_hz": 60,
  "anchor": [50, 164],
  "clips": {
    "walk": {"frames": [0, 1, 2, 3, 4, 5, 6, 7], "ticks": 6, "loop": "cycle", "gait": true,
             "events": [{"at": 0, "name": "step"}, {"at": 4, "name": "step"}]},
    "slash": {"frames": [8, 9, 10, 11], "ticks": [30, 4, 4, 14], "loop": "once", "role": "enemy",
              "events": [{"at": 0, "name": "tell"}, {"at": 1, "name": "hit"}]}
  }
}
```

- `tick_hz`, `anchor`, and `clips` are required. Take `anchor` from the `report.json` of `cut`.
- `frames` are the numbers of the files in name order. `ticks` is one number or one per frame. `loop` is `cycle`, `pingpong`, or `once`.
- `gait: true` for walks and runs writes `gait-<clip>.png`: first half above second half. The front leg must differ in each column. No measurement can tell, so look.
- `role: enemy` warns when fewer than 28 ticks lie between the events `tell` and `hit`. That is too short for a player to react.

Output: `sheet.png`, `sheet.json` in the Aseprite array format with a tag per clip, `clips.json` with ticks, milliseconds, events, and the anchor, and a preview per clip.

Starting points at 60 ticks per second; adjust by watching the preview:

| Motion | Frames | Ticks each |
| --- | --- | --- |
| Idle | 4 to 6 | 8 to 12, longer at both ends |
| Walk | 8 | 6 |
| Run | 6 to 8 | 4 to 5 |
| Attack | 4 to 6 | wind-up long, strike 3 to 4, recovery medium |
| Impact effect | 4 to 6 | 2 to 4 |

The timing carries the feel more than extra frames do. Change `ticks` before drawing more.
