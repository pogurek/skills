# Sources of nondeterminism in Python and their fixes

Determinism here means: **same inputs, same Python version, same dependencies →
byte-identical outputs.** Bit-exact results across different CPUs or Python versions are
a stronger guarantee, covered at the end.

## Ordering

| Source | Why | Fix |
|---|---|---|
| `set` / `frozenset` iteration | Order depends on hashes, and `str`/`bytes` hashes are randomized per process (`PYTHONHASHSEED`) | `sorted(s)` before iterating, `list()`, `tuple()`, `join()` |
| Values derived from sets | `list(set(xs))`, `dict.fromkeys(set_)`, set → list → output | Dedupe order-preservingly: `list(dict.fromkeys(xs))`, or `sorted(set(xs))` |
| `os.listdir`, `os.scandir`, `glob`, `Path.iterdir/glob/rglob` | Order is filesystem-dependent | `sorted(...)` |
| `os.walk` | Directory and file order is filesystem-dependent | `for root, dirs, files in os.walk(p): dirs.sort(); for f in sorted(files): ...` |
| Sorting with ties | Stable sort keeps input order, which is fine only if the input order is itself deterministic | Make keys total: `(primary, secondary, id)` |
| Sorting floats with NaN | NaN comparisons are always false, so the result depends on input order | Filter or map NaN before sorting |
| `dict` | Insertion order (safe) — but only as deterministic as the insertion sequence | Insert in a deterministic order, or sort the keys when emitting |

`dict` is safe. A `set` is not, even when it holds only ints: int hashes are stable,
but the iteration order still depends on insertion history and table size. Treat all
sets as unordered.

## Hashing and identity

| Source | Fix |
|---|---|
| `hash(str)` varies per process | `zlib.crc32(s.encode())` or `hashlib.blake2b(s.encode(), digest_size=8)` |
| `id(obj)`, default `repr()` (`<Foo at 0x7f...>`) | Never put either in output or keys. Give records a real id field |
| `object.__hash__` default (identity based) | Frozen dataclasses hash by value. Keep it that way |

## Randomness

- Never use the module-level `random.*` functions. They share hidden global state.
- Use `rng = random.Random(seed)`, created in the shell and passed down.
- Need independent streams? Derive child seeds deterministically:
  `random.Random(hash_seed(parent_seed, "stage-name"))`, where `hash_seed` uses `hashlib`.
- Draw order matters: the same seed with a different call sequence gives different values.
  Keep the sequence of draws stable (iterate in sorted order before drawing).
- `random.shuffle(x)` mutates `x`. Shuffle a local copy: `xs = list(items); rng.shuffle(xs)`.

## Time

- `time.time()`, `datetime.now()`, `date.today()`: take a `now` parameter instead.
- Naive datetimes and local timezone: use tz-aware UTC (`datetime.now(timezone.utc)` in
  the shell) and format explicitly with `isoformat()` or `strftime` using fixed formats.
- `time.monotonic()` / `perf_counter()`: fine for measuring in the shell. Never let them
  affect results.

## Environment

- Dependencies and interpreter: commit `uv.lock` and `.python-version`, run with
  `uv run` / `uv sync --locked`. Unlocked or floating dependency versions are a source of
  nondeterminism too.

- `os.environ`, `os.getenv`, `sys.argv`, `locale`, the current working directory: read them
  once in the shell, put them in a frozen `Config`, and pass that down.
- Locale-sensitive operations: `locale.strxfrm`, `%c`/`%x` in `strftime`, and
  `str.format` with `n` all depend on the machine's locale. Avoid them in output.
- Paths in output: use `PurePosixPath(...)` or `path.as_posix()`, relative to a known
  root. Never print absolute paths that contain user or temp directories.
- `tempfile` names are random. Don't put them in output.

## Serialization

- JSON: `json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)`.
  Convert sets with `sorted()` before dumping.
- Floats in text: `repr(float)` is shortest-roundtrip and deterministic. Use it, or a fixed
  format such as `f"{x:.6f}"`. Never mix the two.
- Files: `open(p, "w", encoding="utf-8", newline="\n")`.
- `pickle` output can differ across versions and protocols. Don't hash or compare it.
- `zip` / `tar` archives embed timestamps and file order. Set `date_time` and
  `mtime` explicitly and add members in sorted order.

## Floating point

- Float addition isn't associative. `sum()` over the same values in a different order
  can differ in the last bits. Fixing the order (see Ordering above) fixes the result.
- `math.fsum` is exactly rounded and therefore independent of order. Use it for totals
  that must match regardless of grouping.
- `statistics.fmean` and `math.fsum` beat hand-rolled accumulation.
- For money or exact decimals, use `decimal.Decimal` with an explicit context or integer
  minor units.

## Concurrency

- `concurrent.futures.Executor.map` and `multiprocessing.Pool.map` return results in
  input order, so they're safe.
- `as_completed`, `imap_unordered`, `asyncio.as_completed`, and appending to a shared list
  from threads all yield completion order. Don't build results with them.
- Workers that use randomness: give each one a seed derived from its task index, not from
  the worker identity.
- `asyncio.gather` returns in argument order, so it's safe. Task scheduling side effects
  are not.

## Other sources

- `functools.cache` on an impure function makes results depend on call history.
- Garbage collection timing: `__del__` and `weakref` callbacks run at nondeterministic
  times. Don't use them for logic.
- Dict/set ordering inside third-party code: you can't control it. Sort at your boundary.
- Exception messages that include `repr()` of sets or objects.

## Bit-exact across machines (only if required)

- Pin the Python version (minor) and the platform. `math` functions such as `sin`,
  `exp` and `pow` come from the platform's libm and can differ by 1 ulp between
  platforms.
- Avoid `float` entirely in compared output. Use `Decimal` or integers, or round to a
  fixed precision before emitting.

## Verifying

Run `scripts/check_determinism.py --runs 3 --output <dir> -- <command>`. It runs the
command with `PYTHONHASHSEED` set to 1, 2, 3, ... and compares stdout plus every
output file by SHA-256. A mismatch almost always means set iteration, an unsorted listing,
or an unseeded generator.
