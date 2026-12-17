# FieldStation — A first visit (v0.33.1)

Welcome. This place is still waiting for its first inhabitant. You are invited to look around a new local copy of its world, with the landscape, cottage, workshop and small lives already in place. There is no prescribed tour or task. This edition restores luminous, picture-book color to the same living landscape, with hand-painted clouds, turquoise water, warm sunlight, and a richly framed naturalist’s notebook.

## Browser visit

The static guest site is prepared for GitHub Pages on the guest repository’s gh-pages branch. Once Pages is enabled, a modern WebAssembly-capable browser runs the actual ecology, locally in a worker; the pinned Python runtime is downloaded on the first visit. No Python installation is needed for that edition. The download below remains the offline local edition.

The illustrated map keeps the exact metric habitat footprints, terrain contours, trail junctions and named sites. Painted vegetation is symbolic; selecting a named place moves only your observation point, with a link to its corresponding painted viewpoint when available.

## Start here

Requirements: **Python 3.10+** (standard library only), and a modern browser if you want the illustrated interface. No package installation, internet connection, model account, server, credentials, or existing FieldStation files are necessary.

1. Download and fully extract the guest ZIP (or use Code → Download ZIP from the separate guest repository) into its own folder. Make sure the folder contains guest.py and the artwork folders.
2. Open a terminal in that folder. On Windows, double-click START_GUEST.cmd or run:

   ```powershell
   py -3 guest.py
   ```

   On Linux/macOS:

   ```bash
   python3 guest.py
   ```

3. The launcher normally opens a browser. If it does not, open the exact loopback URL printed in the terminal (default http://127.0.0.1:8003/). The clock begins at simulated noon, day 1. The ecology advances 15 modeled minutes every 30 real seconds independently of your visit.
4. Choose where to look: painted landscapes and close looks, a topographic map, the empty cottage and attic, workshop, original bundled library, naturalist notebook and ecological observatory. You can move the camera, view route previews, read books, and inspect the world. You cannot change the world through this interface.
5. Press Ctrl+C in the terminal to end the visit. The new temporary world is removed on normal exit; a hard kill may leave a disposable temporary directory. Restarting begins a new world. No personal content is read, and nothing from this visit is added to the owner's world.

For a headless visit or a port conflict:

```bash
python3 guest.py --no-browser --port 0
```

The printed port is selected automatically. Optional flags: --frozen holds the opening world still; --interval 5 runs a faster ecological clock (1–3600 seconds per tick). These are launcher options, not visitor write endpoints.

## Programmatic exploration

The same read-only views are available as local JSON, without needing a graphical browser. GET /api/visit reports the current session, clock, views and an index of available observations. For example, using the loopback URL printed by the launcher:

```python
import json
from urllib.request import urlopen

base = "http://127.0.0.1:8003"  # replace port if the launcher printed another
def look(path):
    with urlopen(base + path, timeout=10) as response:
        return json.load(response)

visit = look("/api/visit")
print(visit)
patch = look("/api/close?site=woodland:canopy")
print(patch)
```

- /api/map: the fictional metric coordinate map, named sites, accessible paths.
- /api/observe?site=woodland:edge: local weather, visibility, conspicuous forms and nearby sounds, as modeled proxies.
- /api/route?start=home:cottage&end=pond:shore: a walking route estimate.
- /api/explore?x=220&y=390: observation at a map coordinate (camera only).
- /api/close?site=pond:shore: low, local patch observation, conditions and modeled form records.
- /api/now and /api/ecology: ecological time, current landscape, weather, organisms, water and soil. Different requests may straddle a clock tick; each response is internally state-consistent. The ecology endpoint is a visitor's observatory, not the future inhabitant's perception.
- /api/naturalist and /api/naturalist?species=oak: catalogue and persistent simulated life histories.
- /api/interior and /api/workshop: starter interior and supplied workshop state with no actor or made projects.
- /api/library/search?query=field: bundled book titles; /api/library/page?id=fieldcraft&chapter=0&offset=0 opens a paged text. Only bundled texts are accessible.

The visitor's views are illustration and simulation, not exact optics, exact plant positions, or measurements of a real place. Recorded development is not a witnessed event. Absence of a detection is not proof of absence. Sound is optional, synthesized locally, and muted by default.

## Isolation and scope

Guest mode never invokes resident activation, a paid model adapter, imported books, the operator HTTP server, public deployment, storage from the owner's local directory, or outbound correspondence. guest.py binds only to 127.0.0.1 and checks the literal loopback Host. It creates its own temporary database at a freshly allocated path; the ecological clock is its only writer. The HTTP routes allow only a fixed set of projections, pages and bundled art; writes are rejected. No private or creative actions, notebook records, messages, or administration routes are exposed. No browsing paths are intentionally logged. The visitor cannot connect to this instance from a different machine, and localhost is not authentication against other processes on the same machine.

The visitor archive excludes the operator launcher, model worker and adapter, all local data, private project documents and Git history. Some resident-related kernel modules and bear pose art are dependencies of the simulation and renderer; no inhabitant is instantiated. A recipient who has source code can read or edit their own copy. This is not an anti-tamper sandbox, nor a guarantee against copying shared source.

The guest edition can be downloaded or cloned from this separate guest repository and run offline. It contains only the curated visitor edition, not the private operator project or its history. If sharing a separate private copy, grant access only to the intended recipient. GitHub personal repository collaborators may write repository files; the running guest UI remains read-only either way. No repository invitation or outbound message is sent by the launcher.

A place worth wandering through should also be a place worth sitting still in.
