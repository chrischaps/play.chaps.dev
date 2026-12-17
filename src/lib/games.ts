// What the front page knows: games.toml (the words, the shelves, the pins)
// and, once build.py has run, public/play/games.json (what the player was
// given, with each poster and film path resolved beside its bundle).
//
// Without a build (a bare `npm run dev`), the cards still draw from
// games.toml alone; a poster or film that is a path in the game's repo has
// no file yet, so the card shows its title over a colour of its own.
import fs from 'node:fs';
import path from 'node:path';
import { parse } from 'smol-toml';

export type Kind = 'game' | 'demo';

export interface Game {
  id: string;
  title: string;
  line?: string;
  controls?: string;
  touch?: string;
  orientation?: string;
  page?: string;
  /** Resolved from the front page: `play/games/<id>/…`, or an https URL */
  video?: string;
  poster?: string;
  film?: string;
  kind: Kind;
  featured: boolean;
  /** Plays with sound, from its controls line ("silent · …" says not) */
  sound: boolean;
  /** Where it comes from, for the footer's credit: "chrischaps/Float" */
  from: string;
  /** play/?game=<id>, or <id>/ for a game with a player of its own */
  href: string;
  /** Has a player of its own (games.toml's `export`), in <id>/ */
  own: boolean;
}

export interface Site {
  games: Game[];
  /** The Flint commit the player was built from */
  flint: string;
  /** False when public/play has not been built: posters may be missing */
  built: boolean;
}

const ROOT = process.cwd();
const WORDS = ['title', 'line', 'controls', 'touch', 'orientation', 'page', 'film'] as const;

function read(file: string): { games: any[] } | null {
  return fs.existsSync(file) ? JSON.parse(fs.readFileSync(file, 'utf8')) : null;
}

/** `folder` is the player's: `play`, or the game's own */
function media(value: unknown, built: boolean, folder: string): string | undefined {
  if (typeof value !== 'string' || !value) return undefined;
  if (/^https?:\/\//.test(value)) return value;
  // A path: games.json's is from the player's folder; games.toml's is in
  // the game's repo, which only the build copies out.
  return built ? `${folder}/${value}` : undefined;
}

export function loadSite(): Site {
  const toml = parse(fs.readFileSync(path.join(ROOT, 'games.toml'), 'utf8')) as any;
  const shared = read(path.join(ROOT, 'public', 'play', 'games.json'));
  const builtFrom = path.join(ROOT, 'public', 'play', 'built-from.txt');
  const flintLine = fs.existsSync(builtFrom)
    ? fs.readFileSync(builtFrom, 'utf8').split('\n').find((l) => l.startsWith('flint '))
    : undefined;
  const flint = (flintLine?.slice(6).trim() || String(toml.flint?.ref ?? '')).slice(0, 40);

  const listed = (toml.game ?? []) as any[];
  const listingOf = (g: any) => (g.export ? read(path.join(ROOT, 'public', g.id, 'games.json')) : shared);
  const built = listed.some((g) => listingOf(g) !== null);
  const games: Game[] = [];
  for (const g of listed) {
    const own = typeof g.export === 'string';
    const folder = own ? g.id : 'play';
    const listing = listingOf(g);
    const entry = listing?.games.find((e) => e.id === g.id);
    // A build of some games (build.py --only) shows only those.
    if (built && !entry) continue;
    const source = entry ?? g;
    const words: Record<string, string | undefined> = {};
    for (const key of WORDS) {
      const value = source[key] ?? g[key];
      words[key] = typeof value === 'string' && value ? value : undefined;
    }
    const controls = words.controls ?? '';
    games.push({
      id: g.id,
      title: words.title ?? g.id,
      line: words.line,
      controls: words.controls,
      touch: words.touch,
      orientation: words.orientation,
      page: words.page,
      film: words.film,
      video: media(source.video ?? g.video, built, folder),
      poster: media(source.poster ?? g.poster, built, folder),
      kind: g.kind === 'demo' ? 'demo' : 'game',
      featured: g.featured === true,
      sound: !/^\s*silent\b/i.test(controls),
      from: g.repo ?? 'chrischaps/Flint',
      href: own ? `${g.id}/` : `play/?game=${encodeURIComponent(g.id)}`,
      own,
    });
  }
  return { games, flint, built };
}

/** A colour of the game's own, from its id, for a card with no picture. */
export function hueOf(id: string): number {
  let h = 0;
  for (const c of id) h = (h * 31 + c.charCodeAt(0)) % 360;
  return h;
}
