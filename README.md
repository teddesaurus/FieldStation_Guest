# FieldStation — browser guest edition (v0.33.1)

This branch is the static GitHub Pages site. Open the deployed site rather than `index.html` as a local file. Each tab runs the actual Python/SQLite ecology in its own WebAssembly worker. The runtime (Pyodide 314.0.8) loads from jsDelivr on first use; the FieldStation source and art come from this site. There is no model, login, shared database, server-side ecology, or write endpoint. Tabs may pause when the browser suspends them; no catch-up is invented. Navigation preserves the current guest world; refreshing or closing the outer tab resets it. The download on the main branch remains an offline local Python edition.

The simulation and its illustrations are modeled, not measurements of a real place. No private project history, database, operator launcher, credentials or user records are present.
