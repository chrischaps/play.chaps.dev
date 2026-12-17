# CLAUDE.md

play.chaps.dev: a front page (Astro 4 + Tailwind 3, chaps.dev's palette with an ember accent) over Flint's web player, which `build.py` exports into `public/play/`. README.md has the layout and the commands.

- **Everything is pinned.** `games.toml`'s `[flint] ref` and each game's `ref` are full commit SHAs, so the site changes only when that file does. A trial against another Flint: `gh workflow run deploy.yml -f flint_ref=<ref>` (deploys nothing).
- **The player's page is Flint's** (`crates/flint-player/index.html`, its "doorway"). Change the gate, the film fallback or the player's own list there, not here. `build.py` passes `--home ../`, so a bare `play/` sends the visitor to this front page and `quit_game()` comes back to it (Flint#1813). An `?embed=1` iframe keeps the player's own list.
- **The front page has no `/_astro/` files** (`inlineStylesheets: 'always'`, `is:inline` scripts, relative URLs), so it works at any path. Keep it that way: the github.io address and local folders depend on it.
- **Old addresses are the player's.** `/?game=`, `/?bundle=`, `/?scene=` and `/?embed=` are sent to `play/` by the first script in `src/layouts/Base.astro`. chaps.dev's iframes use `/?game=<id>&embed=1`.
- **An `export` game isn't built here.** SkiMountain has Rust packages of its own and a private repo, so it comes as a finished `flint export web` folder (a release asset of this repo, held to its `sha256`) and is served from `skimountain/` with its own player. A new Flint pin doesn't reach it. README.md, "A game with a player of its own", has the commands.
- `kind` and `featured` in `games.toml` are this page's alone. `build.py`'s `PUBLIC` is what goes to `flint export web --meta`, and export refuses a key it doesn't know.
- Flint's own "Web trial" workflow builds the player and exports Sun Prints at every engine commit. Sun Prints is a `path` game, a folder of the Flint checkout.
