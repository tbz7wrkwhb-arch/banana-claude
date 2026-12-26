# Bar Hutch Concept Renders

Generates photorealistic concept renders of a custom freestanding bar hutch
using Google AI Studio's Gemini image generation API, called directly via
`urllib.request` (no pip dependencies).

## Setup

1. Get a free API key at https://aistudio.google.com/apikey
2. `export GEMINI_API_KEY="your-key-here"`

## Run

```shell
python3 render_hutch.py
```

Generates three renders into `./renders/`:

| View | Description |
|---|---|
| `front` | Full front elevation, straight-on |
| `situ` | 3/4 angle view in situ against a plaster wall |
| `detail` | Close-up of the countertop / ledger-cleat detail over the fridge |

## Options

```shell
python3 render_hutch.py --views front,situ        # subset of views
python3 render_hutch.py --resolution 4K            # 1K, 2K (default), 4K
python3 render_hutch.py --model gemini-2.5-flash-image  # older model, about 1K output only
python3 render_hutch.py --output-dir /path/to/dir
```

## Design spec baked into the prompts

- **Footprint:** 46"w x 22"d x 80"h, freestanding, no wall attachment (rental-safe)
- **Base (34.5"h):** 24"w open-back cavity for a built-in beverage fridge +
  ~20"w closed cavity with a pull-out trash drawer, split by a 3/4" plywood divider
- **Countertop:** 1.5" thick, on ledger cleats, spans over the fridge with a clearance gap
- **Upper section (44"h x 12"d):** recessed 10" back, open shelving / glass-and-cane doors
- **Materials (design bible):** walnut, brushed brass, matte black iron, bouclé,
  buttery leather, terracotta (accent), warm plaster (background), rattan/cane
