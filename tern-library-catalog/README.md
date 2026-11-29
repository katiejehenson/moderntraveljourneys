# Modern Travel Journeys – Tern Library Catalog

A static, single-page catalog of the Modern Travel Journeys Tern library (Workflows, Email Templates and Forms), prepared by VAST365 on November 29, 2026. Nothing in Tern was changed.

## What's here

```
index.html              The page (plain HTML, no build step needed to view)
assets/css/styles.css   VAST365 styles, dark mode and print/PDF rules
assets/js/main.js       Dropdown open/close, mobile table labels, print handling
data/catalog.json       The inventory the page was built from
tools/                  Generator used to build index.html (optional)
  build.py              Builds index.html, styles and data into ../site
  data.py               Inventory transcribed from Tern
  style.css             Source stylesheet (copied to assets/css/styles.css)
```

The only outside request is the Raleway font from Google Fonts.

## Where it lives

This folder sits in the `moderntraveljourneys` repository beside the existing guides. If GitHub Pages is turned on for the repository (Settings → Pages → Deploy from a branch → `main`, `/ (root)`), the catalog is served at:

`https://katiejehenson.github.io/moderntraveljourneys/tern-library-catalog/`

The repository is public, so anything in this folder can be seen by anyone with the link.

## Edit

- Wording and layout: edit `index.html` directly.
- Colors and fonts: the variables at the top of `assets/css/styles.css` (`--turq`, `--sec`, `--light`, `--navy`).
- To regenerate after a new Tern inventory: update `tools/data.py`, then run `python3 tools/build.py` from the `tools` folder (Python 3.9+, no packages needed). It writes a fresh `site/` folder beside it; copy its contents back into this folder.

## Save as PDF

Use the **Save as PDF** button or your browser's Print command, choose "Save as PDF", and turn on "Background graphics". All dropdowns open automatically when printing.
