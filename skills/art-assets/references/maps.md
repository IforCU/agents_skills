# Maps

The picture and the game data are separate. An image AI cannot place a door where the data says, and a script cannot see that a painted rock is solid. Write the data, draw it with `map check`, and compare the two.

## Ground tiles

1. Draw each material as its own picture, straight down and evenly lit.
2. Make the tileset:

```text
python scripts/art_assets.py tiles --material grass=grass.png --material water=water.png --tile 64 --texture-scale 0.25 --variants 3 --edge "#5b4a2c:2" --edge "#a8dfe2:3" --wobble 0.05 --seed 7 --out art/tiles
```

| Option | Use |
| --- | --- |
| `--material name=none` as the second | A see-through material, for a path or bridge laid over another layer |
| `--texture-scale` | Shrinks the material first. Set it so that a blade of grass or a ripple has the right size beside the character |
| `--variants` | More versions of each tile against visible repeats. 3 or 4 is plenty |
| `--edge` | A band of one color where the materials meet, inside the second material. Repeat it for more bands, from the first material inward: here dark earth, then light foam. Together at most a quarter of the tile. Without a band the border looks cut out |
| `--wobble` | Unevenness of the border. 0.03 to 0.08 looks natural; from 0.2 on it is jagged, and the bumps visibly repeat with every tile |

The set has 16 tiles per variant, one for every combination of corners. The border comes from one shared mask, and the script proves that all neighbors join. What it cannot prove is that the material looks good when repeated: look at `review.png` for spots that catch the eye.

`wrap` makes one repeating picture instead. `--axis x` for a scrolling layer, `--axis xy` for a floor.

## Map file

Keep it in one folder with everything it names. Paths are relative and cannot leave that folder. Unknown keys are errors.

```json
{
  "schema": "art-assets.map.v1",
  "size": [256, 192],
  "tile_layers": [
    {"name": "ground", "tileset": "tiles/tileset.json",
     "vertices": [[0, 0, 0, 1, 1], [0, 0, 0, 1, 1], [0, 0, 0, 0, 0], [0, 0, 0, 0, 0]]}
  ],
  "props": {
    "chest": {"image": "props/chest.png", "anchor": [24, 46], "solid": true, "layer": "sorted",
              "footprint": {"shape": "ellipse", "size": [36, 18], "offset": [0, -9]}}
  },
  "objects": [{"id": "chest-1", "prop": "chest", "at": [120, 90], "flip": false, "scale": 1}],
  "collision": {
    "actor_radius": 8,
    "walk": [[[0, 0], [256, 0], [256, 192], [0, 192]]],
    "solids": [{"rect": [0, 0, 60, 12]}],
    "blocked_materials": ["water"]
  },
  "spawns": {"start": [40, 150]},
  "exits": [{"id": "east", "rect": [240, 140, 16, 40], "to": "cave:west"}],
  "points": [{"id": "open-chest", "at": [120, 85], "reach": 30}],
  "seed": 0
}
```

- **Coordinates** are pixels, x to the right, y down. `size` is a multiple of the tile size, at most 4096 a side.
- **`vertices`** are corners, not tiles: one more row and column than there are tiles. 0 is the first material, 1 the second. A value covers half a tile on each side, so a strip one corner wide is about one tile wide. Give paths and rivers two corners.
- **`background`** is a painted picture under everything, instead of or below tile layers.
- **`props`**: `anchor` is the pixel of the picture that lands on `at`, usually where it touches the ground. Copy `anchor` and `footprint` from `items.json`. `layer` is `back` for flat things, `sorted` for things a character walks around, `front` for roofs and treetops.
- **`footprint`** is the part that touches the ground, not the whole picture. `offset` is the way from the anchor to its center. The suggestion comes from the lowest strip of the picture; widen it for wide objects.
- **`collision`**: outside `walk` is blocked; leave it out to allow the whole map. `solids` hold one of `rect` `[x, y, width, height]`, `ellipse` `[center x, center y, radius x, radius y]`, or `polygon` `[[x, y], ...]`. With several tile layers, the highest material that is not see-through decides, so a bridge over water can be walked on.
- **`actor_radius`** is half the width of the character's feet, not of the picture.
- **`points`** are things to reach: within `reach` pixels, with nothing solid between. A chest does not hide itself.

## Check and export

`map check` draws `preview.png` in the real drawing order and `debug.png`: red is blocked, green can be reached, blue is open ground that cannot be reached. It fails if a start is blocked or an exit or point cannot be reached. `too narrow` means that a character three quarters as wide would fit.

Compare `debug.png` with `preview.png`. The check knows only the data: a painted wall without a `solid` counts as open ground.

`map export --format tiled` runs the same check, writes `map.tmj` with its pictures, and redraws the map from the written files to prove that they match. The layers are `background`, the tile layers, `back`, `sorted`, `front`, and the hidden layers `collision`, `spawns`, `exits`, `points`.

- Use the `collision` layer in the engine. It is the finished result. The boxes on single tiles are only for painting new maps in Tiled; they do not know about a bridge on a higher layer. Never use both.
- Opening the file in Tiled and in the engine is not tested here. Say so.

## Scrolling background

1. Draw each layer with the flat color above it. Cut it with `cut --layout still --key magenta --allow-edge-touch --margin 0`. Name the key color; the scenery fills much of the border.
2. Make it repeat: `wrap --axis x`.
3. Describe the scene and test it:

```json
{
  "view": [960, 540],
  "camera": {"x": [0, 1920], "y": [0, 0]},
  "aspects": ["16:9", "19.5:9", "4:3"],
  "layers": [
    {"id": "sky", "image": "sky.png", "factor": [0, 0], "scale": 1.4, "offset": [-200, -100], "cover": true},
    {"id": "hills", "image": "hills.png", "factor": [0.4, 0], "offset": [0, 166], "repeat_x": true}
  ]
}
```

- Layers go from back to front. Position on screen = `offset` - camera × `factor`. 0 stands still, 1 moves with the ground.
- `cover` tests that no gap opens at either end of the camera on any listed screen shape. The report says how many pixels are missing and where.
- `repeat_x` tests the seam. The backmost layer must be opaque, and should have `cover`; without it, gaps go unseen (`back_not_covered`).
- Farther layers: lower contrast, less detail, colors closer to the sky. Otherwise they compete with the characters.
