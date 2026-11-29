# Patterns: before → after

## 1. Stateful class → data + functions

Before:

```python
class Cart:
    def __init__(self):
        self.items = []

    def add(self, sku, qty, price):
        self.items.append((sku, qty, price))

    def total(self):
        return sum(q * p for _, q, p in self.items)
```

After:

```python
from dataclasses import dataclass, replace
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class Line:
    sku: str
    qty: int
    price: Decimal


@dataclass(frozen=True, slots=True)
class Cart:
    lines: tuple[Line, ...] = ()


def add_line(cart: Cart, line: Line) -> Cart:
    return replace(cart, lines=(*cart.lines, line))


def total(cart: Cart) -> Decimal:
    return sum((l.qty * l.price for l in cart.lines), Decimal(0))
```

Use `Decimal` (or integer cents) for money. Float rounding is deterministic, but
it surprises people.

## 2. Accumulate locally, return frozen

Local mutation is allowed and is often the clearest way to write the code:

```python
from collections.abc import Iterable, Mapping
from types import MappingProxyType


def group_by_owner(files: Iterable[FileInfo]) -> Mapping[str, tuple[FileInfo, ...]]:
    acc: dict[str, list[FileInfo]] = {}
    for f in files:
        acc.setdefault(f.owner, []).append(f)          # local: fine
    return MappingProxyType(
        {owner: tuple(acc[owner]) for owner in sorted(acc)}  # frozen + ordered keys
    )
```

What's forbidden is mutating something the caller handed you:

```python
def normalize(rows: list[Row]) -> list[Row]:
    rows.sort(key=lambda r: r.id)      # FP003: mutates the caller's list
    return rows

def normalize(rows: Iterable[Row]) -> tuple[Row, ...]:
    return tuple(sorted(rows, key=lambda r: r.id))
```

## 3. Nested update

```python
@dataclass(frozen=True, slots=True)
class Address:
    city: str
    zip: str

@dataclass(frozen=True, slots=True)
class User:
    name: str
    address: Address

def move(user: User, city: str, zip_: str) -> User:
    return replace(user, address=replace(user.address, city=city, zip=zip_))
```

If you keep writing three or more levels of `replace`, the data model is too deep.
Flatten it.

## 4. Tagged union + match instead of inheritance

```python
from dataclasses import dataclass
from typing import assert_never  # Python 3.11+; on 3.10 use: raise AssertionError(s)


@dataclass(frozen=True, slots=True)
class Circle:
    r: float

@dataclass(frozen=True, slots=True)
class Rect:
    w: float
    h: float

Shape = Circle | Rect


def area(s: Shape) -> float:
    match s:
        case Circle(r=r):
            return 3.141592653589793 * r * r
        case Rect(w=w, h=h):
            return w * h
        case _:
            assert_never(s)
```

Add a case, and the type checker (if one is used) flags every `match` that doesn't handle it.

## 5. Effects as parameters

```python
import random
from datetime import datetime


def sample_cohort(users: Sequence[User], k: int, rng: random.Random) -> tuple[User, ...]:
    ordered = sorted(users, key=lambda u: u.id)    # fixed order before sampling
    return tuple(rng.sample(ordered, k))


def is_expired(token: Token, now: datetime) -> bool:
    return token.expires_at <= now
```

Sort before sampling. `rng.sample` over a sequence built from a set is still
nondeterministic, even with a fixed seed.

## 6. Config as a value

Boundary config usually comes from a pydantic-settings `Settings` in the shell
(see `pydantic.md`). The core receives a plain frozen value like this one:

```python
# config.py  (core)
@dataclass(frozen=True, slots=True, kw_only=True)
class Config:
    input_dir: Path
    seed: int
    threshold: float

    def __post_init__(self) -> None:
        if not 0.0 <= self.threshold <= 1.0:
            raise ValueError(f"threshold must be in [0, 1], got {self.threshold}")
```

```python
# main.py
# fp: shell
def load_config(argv: Sequence[str], env: Mapping[str, str]) -> Config:
    ...

def main() -> int:
    cfg = load_config(sys.argv[1:], os.environ)
    ...
```

## 7. Core/shell module layout

```
app/
  model.py      # frozen records, unions               (core)
  logic.py      # pure transformations                 (core)
  parse.py      # str/bytes -> records, raises errors  (core: takes text, not paths)
  render.py     # records -> str, canonical formatting (core)
  errors.py     # AppError + subclasses                (core)
  io.py         # read/write files, listing            (# fp: shell)
  main.py       # argv/env/clock/seed -> Config; wiring; top-level except (# fp: shell)
```

Parsing and rendering take and return `str`/`bytes`, not paths or file handles,
so they stay pure and testable.

## 8. Pipelines

```python
def report(rows: Iterable[Row], cfg: Config) -> str:
    valid = (r for r in rows if r.score >= cfg.threshold)
    ranked = sorted(valid, key=lambda r: (-r.score, r.id))
    top = ranked[: cfg.limit]
    return render_table(top)
```

Name each intermediate step. That's clearer than deeply nested calls or a homemade
`pipe()` helper.

## 9. Building strings and bytes

Build with a local list and `"".join(parts)`, or with `io.StringIO` created inside the
function. Both count as local mutation and are allowed.
