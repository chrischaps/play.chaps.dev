#!/usr/bin/env python3
"""Export every game in games.toml into the site's play/ folder.

    python build.py --flint-src <Flint checkout> --player <trunk dist> --flint <flint exe>

The Flint checkout is the one games.toml's [flint] ref names (the deploy
checks it out there; a local run warns when it isn't). Its trunk build of
crates/flint-player is the player, and its flint CLI is the packer.

For each game, fetches its repo at the pinned commit as a tarball (no git
needed; the repos are public) and exports it with `flint export web <game>
--out public/play --player <dist> --name <id> --home ../ --meta key=value...`
(Flint#106), the command any Flint game ships to the web with. Export copies
the player into public/play, packs the bundle into games/<id>/ (so
`play/?game=<id>` finds games/<id>/<id>.flintpack), copies a `video` or
`poster` given as a path in the game's repo beside it, and adds the game to
games.json in games.toml's order. `--home ../` (Flint#1813) has the player's
bare address hand over to the front page, and quit_game() come back to it.
This script then writes built-from.txt: the Flint commit and each game's.

A `path` game is a folder of the Flint checkout (Sun Prints), exported at
the engine's own commit. `--games-src DIR` packs from DIR/<id> folders
already there instead of fetching, for trying a local checkout, and `--only
id,id` builds just those games.

Then `npm run build` makes the front page and copies public/ (play/ with it)
into dist/, which is the site.
"""

import argparse
import io
import json
import re
import shutil
import subprocess
import sys
import tarfile
import tomllib
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ID = re.compile(r"^[a-z0-9_-]+$")
SHA = re.compile(r"[0-9a-f]{40}")
# What the player shows (games.json, through export's --meta). repo and ref go
# in built-from.txt; kind and featured are the front page's alone.
PUBLIC = ("title", "line", "controls", "touch", "orientation", "page", "video", "poster", "film")
# What `orientation` may say; unset, a phone turns the game freely.
ORIENTATIONS = ("landscape",)
KINDS = ("game", "demo")


def local_folder(flint_src, game):
    """A `path` game's folder in the Flint checkout, or None if it isn't one."""
    root = flint_src.resolve()
    folder = (root / game["path"]).resolve()
    return folder if folder.is_relative_to(root) and folder.is_dir() else None


def load(path, flint_src):
    with open(path, "rb") as f:
        doc = tomllib.load(f)
    pin = doc.get("flint", {}).get("ref", "")
    if not SHA.fullmatch(pin):
        sys.exit(f"{path}: [flint] ref must be a full Flint commit SHA, not {pin!r}")
    games = doc.get("game", [])
    seen = set()
    featured = 0
    for g in games:
        for key in ("id", "title"):
            if not g.get(key):
                sys.exit(f"{path}: a game has no {key}: {g}")
        if not ID.match(g["id"]):
            sys.exit(f"{path}: id {g['id']!r} must be lowercase letters, digits, - and _")
        if g["id"] in seen:
            sys.exit(f"{path}: two games are called {g['id']!r}")
        if g.get("orientation") is not None and g["orientation"] not in ORIENTATIONS:
            sys.exit(f"{path}: {g['id']}: orientation must be one of {ORIENTATIONS}, not {g['orientation']!r}")
        if g.get("kind", "game") not in KINDS:
            sys.exit(f"{path}: {g['id']}: kind must be one of {KINDS}, not {g['kind']!r}")
        featured += bool(g.get("featured"))
        if g.get("path") is not None:
            # A folder of the Flint checkout, built at the engine's own commit: no pin
            if g.get("repo") or g.get("ref"):
                sys.exit(f"{path}: {g['id']}: give `path` (a folder of Flint) or `repo` and `ref`, not both")
            if local_folder(flint_src, g) is None:
                sys.exit(f"{path}: {g['id']}: path {g['path']!r} is not a folder of {flint_src}")
        else:
            for key in ("repo", "ref"):
                if not g.get(key):
                    sys.exit(f"{path}: {g['id']}: no {key} (or `path`, for a folder of Flint)")
            if not SHA.fullmatch(g["ref"]):
                sys.exit(f"{path}: {g['id']}: ref must be a full commit SHA, not {g['ref']!r}")
        scene = g.get("scene")
        if scene is not None:
            parts = Path(scene).parts
            if not scene.endswith(".scene.toml") or Path(scene).is_absolute() or ".." in parts:
                sys.exit(f"{path}: {g['id']}: scene {scene!r} must be a .scene.toml path inside the repo")
            folder = local_folder(flint_src, g) if g.get("path") is not None else None
            if folder is not None and not (folder / scene).is_file():
                sys.exit(f"{path}: {g['id']}: no scene {scene!r} in {g['path']}")
        seen.add(g["id"])
    if featured > 1:
        sys.exit(f"{path}: {featured} games say featured = true; the page opens with one")
    return pin, games


def fetch(game, into):
    """The repo at its commit, from GitHub's tarball, unpacked into `into`."""
    url = f"https://codeload.github.com/{game['repo']}/tar.gz/{game['ref']}"
    print(f"fetching {game['repo']}@{game['ref'][:7]}", flush=True)
    with urllib.request.urlopen(url) as r:
        data = r.read()
    if into.exists():
        shutil.rmtree(into)
    into.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        for member in tar.getmembers():
            # Every entry sits under one <repo>-<sha>/ folder: drop it.
            parts = member.name.split("/", 1)
            if len(parts) < 2 or not parts[1]:
                continue
            member.name = parts[1]
            tar.extract(member, into, filter="data")


def export(flint, game, src, player, out, home):
    """`flint export web` (Flint#106). games.toml's words for the game go in
    as --meta, over the game's own bundle.toml [web]. A `video` or `poster`
    that is a path in the game's repo, not a URL, export copies next to the
    bundle."""
    # One scene of the repo (Flint#1803), or the repo whole
    what = src / game["scene"] if game.get("scene") else src
    if not what.exists():
        sys.exit(f"{game['id']}: no {game['scene']} in {game.get('repo') or game.get('path')}")
    cmd = [flint, "export", "web", str(what), "--out", str(out), "--player", str(player)]
    cmd += ["--name", game["id"], "--home", home]
    for key in PUBLIC:
        if game.get(key):
            cmd += ["--meta", f"{key}={game[key]}"]
    print("$ " + " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)
    games = out / "games" / game["id"]
    if not (games / f"{game['id']}.flintpack").is_file():
        sys.exit(f"flint export web wrote no {games}/{game['id']}.flintpack")
    return sorted(p.name for p in games.iterdir())


# Script problems that fail at run time in any player: a call the engine
# doesn't have, or has at another arity, or an import that isn't there.
# Warnings and the rest of `flint check` stay the game's business.
BREAKS = {"unknown-function", "wrong-arity", "missing-module"}


def script_check(flint, game, src):
    """`flint script check` (Flint#694) over what the game packs, against the
    pinned Flint's script API. The web player is the stock one, with no
    game's native extension functions, so a call the API lacks errors in the
    browser on every frame it runs. A game's own engine/ subtree is left out:
    its examples answer to the engine it was synced from. Returns the
    problems, one line each."""
    what = src / game["scene"] if game.get("scene") else src
    r = subprocess.run([flint, "--json", "script", "check", str(what)], capture_output=True, text=True, encoding="utf-8")
    try:
        report = json.loads(r.stdout)
    except json.JSONDecodeError:
        return [f"flint script check gave no report (exit {r.returncode}): {r.stderr.strip()[-400:]}"]
    problems = []
    for d in report.get("diagnostics", []):
        if d.get("severity") != "error" or d.get("code") not in BREAKS:
            continue
        file = Path(d.get("file") or "?")
        try:
            file = file.resolve().relative_to(src.resolve())
        except ValueError:
            pass
        if file.parts and file.parts[0] == "engine":
            continue
        at = f"{file.as_posix()}:{d['line']}:{d.get('column', 1)}" if d.get("line") else file.as_posix()
        problems.append(f"{at}: {d['code']}: {d['message']}")
    return problems


def head_of(checkout):
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=checkout, capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--flint-src", required=True, type=Path, help="the Flint checkout, at [flint] ref")
    ap.add_argument("--player", required=True, type=Path, help="trunk's dist/ for its crates/flint-player")
    ap.add_argument("--flint", required=True, help="its flint CLI, for `flint export web`")
    ap.add_argument("--out", type=Path, default=HERE / "public" / "play", help="the player's folder (emptied first)")
    ap.add_argument("--home", default="../", help="the front page, from --out (default ../)")
    ap.add_argument("--games", type=Path, default=HERE / "games.toml")
    ap.add_argument("--games-src", type=Path, help="pack DIR/<id> instead of fetching each repo")
    ap.add_argument("--only", help="build these games alone (ids, comma-separated), for a local trial")
    args = ap.parse_args()
    # The --meta lines carry games.toml's words (◀ ▶, ·), which a Windows
    # console's code page can't print.
    sys.stdout.reconfigure(errors="backslashreplace")

    if not (args.player / "index.html").is_file():
        sys.exit(f"{args.player} has no index.html: run `trunk build --release` in crates/flint-player")
    # The player is served from play/, so its page must name its script and
    # wasm relative to itself. trunk's default public URL is "/", which
    # points them at the site's root, where they 404 once a game starts.
    rooted = re.findall(r"""['"]/flint-web[^'"]*""", (args.player / "index.html").read_text(encoding="utf-8"))
    if rooted:
        sys.exit(f"{args.player}/index.html loads {rooted[0][1:]} from the site's root: build the player with `trunk build --public-url ./`")
    pin, games = load(args.games, args.flint_src)
    head = head_of(args.flint_src)
    if head != pin:
        print(f"warning: {args.flint_src} is at {head or 'an unknown commit'}, not games.toml's {pin}", flush=True)
    if args.only:
        wanted = args.only.split(",")
        unknown = [i for i in wanted if i not in {g["id"] for g in games}]
        if unknown:
            sys.exit(f"--only: {args.games} has no {', '.join(unknown)}")
        games = [g for g in games if g["id"] in wanted]
    # A path to the CLI, made absolute (a bare name is looked up on PATH).
    flint = str(Path(args.flint).resolve()) if Path(args.flint).is_file() else args.flint

    if args.out.exists():
        shutil.rmtree(args.out)

    work = args.out.parent / (args.out.name + "-src")
    source = [f"flint {head or pin}"]
    broken = []
    for game in games:
        if game.get("path") is not None:
            # In the Flint checkout: packed where it is, at Flint's commit
            src = local_folder(args.flint_src, game)
            source.append(f"{game['id']} flint:{game['path']}")
        elif args.games_src:
            src = args.games_src / game["id"]
            if not src.is_dir():
                sys.exit(f"--games-src: no {src}")
            source.append(f"{game['id']} {game['repo']}@{game['ref']}")
        else:
            src = work / game["id"]
            fetch(game, src)
            source.append(f"{game['id']} {game['repo']}@{game['ref']}")
        problems = script_check(flint, game, src)
        for p in problems:
            print(f"{game['id']}: {p}", flush=True)
        if problems:
            broken.append(game["id"])
            continue
        files = export(flint, game, src, args.player, args.out, args.home)
        print(f"{game['id']}: {', '.join(files)}", flush=True)
    if work.exists():
        shutil.rmtree(work)
    if broken:
        sys.exit(
            f"{', '.join(broken)}: scripts call what Flint {pin[:8]} doesn't have (above). "
            "Move the game's ref to a commit synced with this Flint, or hold the [flint] ref back."
        )

    listing = json.loads((args.out / "games.json").read_text(encoding="utf-8"))
    listed = [g["id"] for g in listing["games"]]
    if listed != [g["id"] for g in games]:
        sys.exit(f"games.json lists {listed}, not games.toml's {[g['id'] for g in games]}")
    if listing.get("home") != args.home:
        sys.exit(f"games.json's home is {listing.get('home')!r}, not {args.home!r}: is the flint CLI older than Flint#1813?")
    (args.out / "built-from.txt").write_text("\n".join(source) + "\n", encoding="utf-8")
    print(f"play: {args.out} ({len(games)} game{'s' if len(games) != 1 else ''})")


if __name__ == "__main__":
    main()
