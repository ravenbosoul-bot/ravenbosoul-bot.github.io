# Sloan VFX portfolio

**Live at https://ravenbosoul-bot.github.io**

A portfolio site for Roblox combat VFX, built like a game menu in light blue and black. Plain HTML, CSS and JavaScript, with no build step.

## Run it

Browsers block parts of the site when `index.html` is opened straight from a folder, so start a small local server in this folder:

```
python3 -m http.server 8000
```

Then open http://localhost:8000.

## What's where

| File | What it does |
| --- | --- |
| `index.html` | The whole site: layout, styles, menu, player and transitions |
| `avatar.js` | The R6 avatar shadow and its idle animation |
| `avatar.webp` | Picture of the avatar, shown when a browser has 3D turned off |
| `clips/` | One video per move or cast. `wall.mp4` holds all eleven previews for the All clips page |
| `sfx/` | Interface sounds |
| `tools/sfx.py` | Generates the files in `sfx/` |
| `fonts.css` | Protest Strike and Sofia Sans Condensed, embedded |
| `three.min.js` | three.js r149, used by the avatar |

## Common edits

- **Rename a clip:** in `index.html`, find `const WORKS` and change its `label`.
- **Swap a video:** replace the file in `clips/`, then update its frame count (at 60 fps) and size in bytes in `WORKS`. The All clips preview comes from `wall.mp4`, so that needs re-rendering too.
- **Change the colours:** search `index.html` for the hex values `#7fd4ff`, `#2ea6f2` and `#0a4f86`.

## Credits

three.js is MIT licensed. Both fonts use the SIL Open Font License.
