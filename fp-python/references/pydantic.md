# Pydantic in a functional, deterministic codebase

Pydantic belongs at the **boundary**: it turns untrusted outside data into frozen, valid
values, and turns values back into canonical output. Inside the core, models are plain
immutable values.

## Shared frozen base

```python
# models.py
from pydantic import BaseModel, ConfigDict


class FrozenModel(BaseModel):
    model_config = ConfigDict(
        frozen=True,          # immutable + hashable (if all fields are hashable)
        extra="forbid",       # unknown fields are errors, not silently dropped
        str_strip_whitespace=False,
        validate_default=True,
    )
```

The template already sets `allowed-bases = ["FrozenModel"]` in `[tool.fp-python]`, so
subclasses in other modules pass FP006/FP007. If you rename the base, update it there. Inheriting from the one shared base is the only model
inheritance allowed. Don't build deeper model hierarchies.

Consider `strict=True` on boundary models where the input is already typed JSON. It
disables coercions like `"1"` → `1`.

## Fields

```python
from decimal import Decimal
from typing import Annotated
from pydantic import Field

Sku = Annotated[str, Field(pattern=r"^[A-Z0-9-]+$")]


class Line(FrozenModel):
    sku: Sku
    qty: int = Field(gt=0)
    price: Decimal = Field(ge=0, decimal_places=2)
    tags: tuple[str, ...] = ()          # tuple, not list
```

- Use `tuple[...]` / `frozenset[...]`, never `list[...]` / `set[...]` (FP008). A frozen model
  with a list field is still mutable through the list.
- Mappings: annotate `Mapping[str, int]`. Pydantic stores a dict, and the read-only
  annotation lets ty reject mutation. For hashable models, store `tuple[tuple[K, V], ...]`
  instead.
- No `default_factory=datetime.now`, `uuid4`, or anything effectful (DT002/DT003). Make the
  field required and have the shell pass the value.
- Use `Decimal` or `int` for money, never `float`.

## Validators are pure

```python
from pydantic import field_validator, model_validator


class Range(FrozenModel):
    lo: int
    hi: int

    @model_validator(mode="after")
    def _ordered(self) -> "Range":
        if self.lo > self.hi:
            raise ValueError(f"lo {self.lo} > hi {self.hi}")
        return self


class Customer(FrozenModel):
    email: str

    @field_validator("email")
    @classmethod
    def _normalize(cls, v: str) -> str:
        return v.strip().lower()
```

Validators may check, normalize and raise `ValueError`. They never do I/O, read the clock,
call services, or depend on validation `context` that varies between runs.

## Parsing at the boundary

```python
from pydantic import TypeAdapter, ValidationError

_LINES = TypeAdapter(tuple[Line, ...])   # module-level adapter is immutable: fine


def parse_lines(raw: str) -> tuple[Line, ...]:
    try:
        return _LINES.validate_json(raw)
    except ValidationError as err:
        raise ParseError(f"invalid lines: {err.error_count()} error(s)") from err
```

- Parsing functions take `str`/`bytes`, not paths, so they stay pure.
- `validate_json` is faster than `json.loads` plus `model_validate`.
- Error messages: `err.errors(include_url=False)` is a deterministic list. Don't log
  `repr(err)` into compared output.

## Updating

```python
updated = line.model_copy(update={"qty": 3})           # no validation: trusted values only
checked = Line.model_validate({**line.model_dump(), "qty": qty_from_user})  # validated
```

## Discriminated unions (tagged unions)

```python
from typing import Annotated, Literal
from pydantic import Field


class Card(FrozenModel):
    kind: Literal["card"] = "card"
    last4: str


class Bank(FrozenModel):
    kind: Literal["bank"] = "bank"
    iban: str


Payment = Annotated[Card | Bank, Field(discriminator="kind")]


def describe(p: Card | Bank) -> str:
    match p:
        case Card(last4=l4):
            return f"card ****{l4}"
        case Bank(iban=iban):
            return f"bank {iban[:4]}…"
```

## Deterministic serialization

- `model_dump()` / `model_dump_json()` emit fields in declaration order (deterministic).
- **`frozenset` fields serialize in set order, which is nondeterministic.** Fix:

```python
from pydantic import field_serializer


class Doc(FrozenModel):
    tags: frozenset[str] = frozenset()

    @field_serializer("tags")
    def _sorted(self, tags: frozenset[str]) -> list[str]:
        return sorted(tags)
```

- Dict fields serialize in insertion order. Build them in sorted order, or sort on output.
- Canonical JSON for hashing or comparing:
  `json.dumps(m.model_dump(mode="json"), sort_keys=True, separators=(",", ":"), ensure_ascii=False)`.
- `Decimal` serializes as a string in JSON mode. Keep it that way (no float round trip).
- Datetimes: keep them tz-aware UTC. `mode="json"` emits ISO 8601.

## Settings (shell only)

```python
# shell/settings.py
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(frozen=True, env_prefix="MYAPP_", extra="forbid")
    seed: int = 0
    input_dir: Path
```

- `BaseSettings` reads the environment, so it's an effect. It lives in the shell (DT009 outside
  it), is instantiated once in `main()`, and the core receives a plain frozen model or the
  specific values it needs, not the `Settings` object.
- Unit tests construct the core config directly. They never set environment variables.

## pydantic dataclasses

`pydantic.dataclasses.dataclass(frozen=True)` is fine when you want validation with
dataclass ergonomics. It's checked by FP006 like stdlib dataclasses.

## Performance

Validation costs time. Validate once at the boundary. Inside the core, construct trusted
values with frozen stdlib dataclasses, or use `Model.model_construct(...)` (no validation)
only in hot paths with values you've already validated, and comment why.
