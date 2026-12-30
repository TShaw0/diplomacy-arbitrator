# Diplomacy Arbitrator

## Status
| Step | Part | State |
|---|---|---|
| 1 | `.map` reader and error checker | Done |
| GUI | Editor for spaces and connections | Done |
| 2 | Drawability test | Next |
| 3 | Map drawing and border editing | Not started |
| 4 | Centers, nations, units (`.map1` to `.map3`) | Not started |
| 5 | Adjudicator | Not started |

## How to use
Needs Python 3.8 or newer, with no extra packages.

    python mapfile.py example.map

`ERROR` lines must be fixed. `WARNING` lines are allowed. Passing does **not**
yet mean the map can be drawn.

## Map editor
    python gui.py

Then use http://127.0.0.1:8000 (it should open by itself).

1. Add each space with its type.
2. For each space, list its neighbors. A line stays red until the other end
   lists it too, with the same mark.
3. Press **Save .map**. Your browser downloads `mymap.map`.

The diagram shows connections, not the finished map. Dot positions are not
saved yet, and saving drops `#` comments.

What the code does:
- `gui.py`: serves the page and runs the Python checker on your map.
- `editor.html`: the layout of the page.
- `editor.ts`: buttons, dragging and the diagram. `editor.js` is its compiled
  form, which the browser runs, so you do not need Node unless you edit it
  (`npx -p typescript@5.6.3 tsc editor.ts --target es2022 --lib es2022,dom`).

## Map files
Plain text. `#` starts a comment. One line per space in each section.
Names use letters, digits and `_`, and are not case-sensitive.

### [spaces]
`NAME TYPE [options]`

- Types: `inland`, `coastal`, `island` (a tile of its own), `sea`.
- `coasts=nc,sc`: the space has separate named coasts.
- `noconvoy`: a fleet here may not convoy (recorded now, enforced in step 5).

### [connections]
`NAME: OTHER(mark) OTHER(mark)`

| Mark | Meaning | Who can move |
|---|---|---|
| `land` | Border without a shared coast | Armies |
| `coast` | Coasts touch | Armies and fleets |
| `water` | Any connection involving a sea | Fleets (and convoy chains) |

Add `bridge`, as in `OTHER(coast,bridge)`, for a link drawn as a dashed line
between tiles that need not touch.

Rules checked:
- Each connection is listed from both ends with the same mark.
- Named coasts are written `SPA/nc` for `coast` and `water`. Plain `SPA` is
  used for `land`. Armies always occupy plain `SPA`, and may also use the
  `coast` connections of any of its coasts.

### Stages (planned)
| File | Adds |
|---|---|
| `.map` | Spaces, connections, border shapes (step 3) |
| `.map1` | Supply centers |
| `.map2` | Nations, colors, ownership |
| `.map3` | Armies and fleets, used in play |

Stages may be skipped or left partly blank. A supply center on an island or
sea will give a warning but be allowed.

## Rules being arbitrated
No adjudication exists yet. The planned base is standard Diplomacy. **Not yet
decided:** whether Imperial Diplomacy extras (such as Constantinople's canal
control) are included from the start.

## Assumptions and agreed behavior
- An island tile does not stop its neighbors' coasts from touching each other.
- A fleet on an island may move to any space connected to it.
- To block passage from one side of an island chain to the other, leave out
  that connection.
- `inland` is a type for landlocked spaces.
