# play.chaps.dev

Games and small worlds made with [Flint](https://github.com/chrischaps/Flint), playing in the browser on WebGPU.

The site is a front page (Astro, in chaps.dev's colours) over Flint's web player at `play/`. `play.chaps.dev/play/?game=float` plays SET + DRIFT. The old addresses, `play.chaps.dev/?game=float` and the `&embed=1` iframes on chaps.dev, still work: the front page sends them on to `play/` before it draws.

It lived in the Flint repo until [Flint#1813](https://github.com/chrischaps/Flint/issues/1813). Flint is a git subtree in every game, so a website inside it would ship its pages in every game.

## What's here

| | |
|---|---|
| `games.toml` | The Flint commit the site is built with, and every game: its repo and commit, its words, its shelf. Every key is described at the top |
| `build.py` | Exports each game with `flint export web` into `public/play/` (the player, `games/<id>/`, `games.json`), and unpacks a game with a player of its own into `public/<id>/` |
| `src/` | The front page. It reads `games.toml` and `public/play/games.json` |
| `.github/workflows/deploy.yml` | Builds Flint at the pin, runs `build.py`, builds the page and deploys it to Pages |

## Adding a game

1. Give the game a `bundle.toml` and a poster (see Flint's book, *Publishing to the web*).
2. Add a `[[game]]` to `games.toml` with its repo and a full commit SHA.
3. Open a PR. It builds the whole site as a trial, and the run's `github-pages` artifact is the site it would deploy.

## A game with a player of its own

The shared player in `play/` is Flint's, with Flint's packages. A game with Rust of its own (SkiMountain's `ski` and `net` packages) can't run on it, and a game in a private repo can't be fetched by the deploy. Such a game is exported on a machine that has it and put up as a release of this repo. `games.toml` names the file (`export`) and its `sha256`, and the deploy unpacks it into a folder of its id: `play.chaps.dev/skimountain/`.

```bash
# In the game, from a clean checkout of the commit that `ref` will name
flint build --web                         # its own web player: <target>/web-player-<key>/
flint export web . --scene scenes/run.scene.toml --name skimountain --player <that folder> \
  --home ../ --meta poster=<a picture in the game> --out dist/web --clean
tar -C dist/web -czf skimountain-web.tar.gz .
sha256sum skimountain-web.tar.gz

# Here: the file, then games.toml's ref, export and sha256 in a PR
gh release create skimountain-<commit> skimountain-web.tar.gz --title "SkiMountain <commit>, for the web"
```

Use a new release for each build, and leave the old one: going back is the old three lines in `games.toml`. The words on the card and the gate are `games.toml`'s, so changing them needs no new export.

## Taking a new Flint

Move `[flint] ref` to the new commit. First, `gh workflow run deploy.yml -f flint_ref=<commit>` builds every game against it without deploying. The weekly scheduled run does the same against Flint `main`.

## Local build

```bash
# A Flint checkout at games.toml's [flint] ref, its player and its CLI
git -C ../Flint worktree add ../Flint-play <ref>
(cd ../Flint-play/crates/flint-player && trunk build --release --cargo-profile web-release --public-url ./ --dist ../../../play.chaps.dev/play-dist)
(cd ../Flint-play && cargo build -p flint-cli --bin flint)

python build.py --flint-src ../Flint-play --player play-dist --flint ../Flint-play/target/debug/flint --only sunprint
npm ci && npm run build
python -m http.server -d dist     # http://localhost:8000/
```

`npm run dev` draws the page from `games.toml` alone when `public/play/` hasn't been built. A card whose poster is a path in its game's repo then shows its title over a colour of its own.
