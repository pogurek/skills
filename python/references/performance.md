# Performance without giving up purity

Immutability costs copies. Most code doesn't care. When profiling shows it does,
use the techniques below. All of them keep the external contract pure: nothing mutable
escapes, and nothing the caller owns is changed.

## Measure first

Use `cProfile` / `time.perf_counter` in a shell script or test. Optimize the hot
function only, and keep its signature and outputs identical.

## Builders: mutate locally, freeze once

```python
def add_many(cart: Cart, new: Iterable[Line]) -> Cart:
    lines = list(cart.lines)      # one copy
    lines.extend(new)             # local mutation
    return replace(cart, lines=tuple(lines))
```

Avoid copying inside the loop, which is quadratic:

```python
for line in new:
    cart = add_line(cart, line)   # copies the tuple every iteration: O(n²)
```

## Prefer streaming inside the core

Generators avoid materializing intermediates. Convert to `tuple` only at the
function's return, or when the data is iterated more than once.

## Compact numeric storage (stdlib)

- `array.array("d", values)` for large float or int columns: about 8 bytes per element
  instead of about 32. Build it locally, then expose it read-only through
  `memoryview(arr).toreadonly()`, or return `bytes(arr)`.
- `bytes` and `bytearray`: build in a local `bytearray`, return `bytes(buf)`.
- Parallel tuples (a column per field) instead of a tuple of records, when you have
  millions of rows. This is the "light data-oriented design" option. Keep it inside one
  module, behind functions.

## Caching

- `functools.cache` only on pure functions with hashable (immutable) arguments.
  Frozen dataclasses are hashable, which is another reason to use them.
- Never cache functions that take `rng`, `now`, or anything mutable.
- For a cache scoped to one call, use a local dict inside the function (local mutation).

## `__slots__` and frozen dataclasses

`slots=True` cuts memory per instance and speeds up attribute access. `frozen=True`
adds a small cost per instance at construction (it goes through `object.__setattr__`).
That cost is rarely significant. If profiling proves it is in a hot constructor, prefer
`NamedTuple` over dropping `frozen`.

## Decimal and int

`int` arithmetic is exact and fast. Integer minor units (cents, micrometers) are usually
faster than `Decimal`, and deterministic in the same way.

## When none of this is enough

Isolate the hot loop in one function that takes immutable inputs and returns immutable
outputs, mutates freely inside, and has a test that pins its outputs. That function is a
pure function as far as the rest of the codebase can tell.
