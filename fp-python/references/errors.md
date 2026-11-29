# Errors: exceptions in a functional codebase

## Principles

1. **Pure functions may raise.** A function that raises the same exception for the same
   input is still deterministic. Raising is how the core signals invalid input or a
   violated invariant.
2. **The core raises, the shell catches.** Broad `try/except` belongs at the top of the
   program (or at one request or job boundary), where errors become exit codes, log lines
   or error responses.
3. **`None` means absence, not failure.** `find_user(id) -> User | None` is fine.
   `parse_date(s) -> date | None` is not, because a malformed date is a failure, so raise.

## One exception module

```python
# errors.py
class AppError(Exception):
    """Base for all expected, domain-level failures."""


class ParseError(AppError):
    def __init__(self, source: str, line: int, msg: str) -> None:
        super().__init__(f"{source}:{line}: {msg}")
        self.source = source
        self.line = line


class ValidationError(AppError):
    pass


class NotFound(AppError):
    pass
```

- Keep the hierarchy shallow: one base, one level of specific errors.
- Setting attributes in `__init__` is allowed (the linter exempts `__init__`).
- Messages are deterministic. Include input values and positions. Never include
  timestamps, `id()`, or `repr()` of sets.

## Validate at construction

```python
@dataclass(frozen=True, slots=True)
class Percent:
    value: float

    def __post_init__(self) -> None:
        if not 0.0 <= self.value <= 100.0:
            raise ValidationError(f"percent out of range: {self.value!r}")
```

Once a value exists, it's valid. Downstream functions don't re-check it.

## Chaining and translation

```python
def parse_row(line_no: int, text: str) -> Row:
    fields = text.split(",")
    try:
        qty = int(fields[1])
    except (IndexError, ValueError) as err:
        raise ParseError("input", line_no, f"bad qty field: {text!r}") from err
    return Row(sku=fields[0], qty=qty)
```

- Catch the narrowest exception types, as close to the cause as possible.
- Always `raise ... from err` when translating. Use `from None` only when the original
  is pure noise.

## Collect vs fail fast

Fail fast by default. When you need to report every problem, collect them locally
(local mutation is fine) and raise once:

```python
def validate_all(rows: Sequence[RawRow]) -> tuple[Row, ...]:
    good: list[Row] = []
    problems: list[str] = []
    for i, raw in enumerate(rows, start=1):
        try:
            good.append(to_row(raw))
        except ValidationError as err:
            problems.append(f"row {i}: {err}")
    if problems:
        raise ValidationError("\n".join(problems))
    return tuple(good)
```

On Python 3.11+, `ExceptionGroup` is an alternative when callers need the
individual exceptions.

## The shell

```python
# fp: shell
def main() -> int:
    try:
        cfg = load_config(sys.argv[1:], os.environ)
        result = run(cfg)
        write_output(cfg.out, result)
    except AppError as err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    except Exception:
        traceback.print_exc()
        return 1
    return 0
```

## Don'ts

- `except: pass` and `except Exception: pass` in any form.
- `except Exception` in the core.
- Exceptions for normal control flow (e.g. `StopIteration` tricks, or raising to break
  out of nested loops). Return a value instead, or restructure the loop.
- `assert` for input validation. Asserts disappear under `-O`. Use them only for internal
  invariants.
- Retry loops in the core. Retries are effects and belong in the shell.
