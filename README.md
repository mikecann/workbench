# Workbench

A 1600 × 900 × 850 mm mobile workbench with a pine frame, plywood top and shelf, and levelling casters. It comes with a 19-page, picture-first build guide in the style of IKEA instructions.

There's a short video of the build here: [I got Opus 5.5 to plan my first proper woodworking project](https://youtube.com/shorts/RM9BaDnaoLQ).

![Cover of the build guide](cover.png)

**[Download the build guide (PDF)](workbench-build-guide.pdf)**

Print it on A4 landscape at 100%. The hardware page then shows every bolt and screw at real size, so you can hold a screw against the page to check it.

## What you need

- Four 4.8 m lengths of 90 × 45 H3 treated pine
- One sheet of 18 mm marine ply (2440 × 1220) and one sheet of 12 mm ply (2400 × 1200)
- 16 M8 × 120 bolts, 14G batten screws, 8G countersunk screws, glue
- Four POWERTEC 17300 levelling casters

The guide has the full shopping list with Bunnings item numbers. It came to about $600 AUD in September 2026, plus a few drill bits if you don't have them. It also has cutting plans for the pine and both plywood sheets.

## How it's built

Each leg is two layers of pine glued and screwed together. The long rails sit in gaps in the outer layer and are bolted straight through, so the top and shelf bear on timber rather than hanging on screws. Cross rails are screwed between the frames, and plywood end panels and a rear brace keep it square.

## Making changes

Every size lives in one file, so you can change the bench and regenerate the whole guide.

| File | What it does |
|---|---|
| `build/model.py` | All part sizes, fixing positions, the pine cutting plan and a clash check. Run `python3 build/model.py` to check the cut list matches the parts. |
| `build/render.py` | Draws the line-art renders in Blender 5.2 with Freestyle. Run `blender -b --factory-startup --python build/render.py`. Add `-- save` to write `workbench.blend`. |
| `build/shots.py` | Camera angles and highlighted parts for each render. |
| `build/make_pages.py` | Builds the A4 pages as SVG in `pages/`. Run `python3 build/make_pages.py`. |
| `build/snap.sh` | Prints the pages to the PDF with headless Chrome. macOS paths. |

`renders/` holds the current renders, so you only need Blender if you change the geometry or camera angles.

## A word of caution

This is a DIY bench for general jobs. Nobody has load-tested it. Don't stand on it, and check the fixings before mounting a big vice or machine. The pine is H3 treated, so wear a mask when cutting and don't burn the offcuts.

## License

The code is under the [MIT License](LICENSE). The build guide, renders and model are under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). You can share and adapt them, including commercially, as long as you credit the original.
