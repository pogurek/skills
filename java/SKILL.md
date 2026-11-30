---
name: java
description: Generate Java 26+ code in one fixed, canonical, human-readable form, so that the same prompt produces the same code every time (same files, names, member order, idioms and formatting). Use this skill whenever the user asks to write, generate or scaffold Java code — especially domain models (entities, value objects, records, enums, aggregates, state transitions, money, IDs) and Lisp-like / S-expression parsing (lexers, tokenizers, recursive-descent parsers, ASTs, printers, small interpreters) — even if they don't mention "canonical" or "deterministic". Also use it when refactoring Java into this canonical style.
---

# Canonical Java (Java 26+)

The goal is **repeatability**: two runs of the same prompt should produce the same Java, ideally
byte for byte. Every time there are two reasonable ways to write something, the variance between
runs comes from picking one at random. This skill removes those choices: for each decision it fixes
exactly one answer. When a rule seems arbitrary, that is the point — any fixed answer beats a
better answer that is only chosen sometimes.

So: do not improvise, do not add "nice extras", do not vary style for taste. If the prompt does not
ask for something, it is not generated. If a situation is not covered here, choose the option that
is closest to the reference examples and the simplest to read.

## Workflow

1. Identify the domain: **domain model**, **S-expression parsing**, or both/other.
2. Read the matching reference file and treat it as the template to copy in structure:
   - Domain model → `references/domain-model.md`
   - S-expression parsing → `references/sexpr-parser.md`
   Reuse its shapes, names, method order, validation and error messages literally wherever the
   prompt allows. Differences from the example should come only from differences in the prompt.
   Do not drop features the reference has and do not add ones the prompt lacks — both are guesses.
3. Derive the file list (rules below), then write files in **alphabetical order by file name**.
4. Run `uv run --no-project python <skill-dir>/scripts/check_canonical.py <source-dir>` on what you wrote and fix
   every reported violation. Then compile with `javac -Xlint:all -Werror --release 26 -d <temp-dir>` and fix every
   error and warning. Look for `javac` on `PATH` first, then in `$JAVA_HOME/bin` (the user- or machine-level
   variable, which a running shell may not have picked up yet). Use the highest available release ≥ 21 if 26 is not
   installed, and say so; only if no JDK exists at all, say the code was not compiled. Compile into a temporary
   directory so no `.class` files are left in the project.
5. Respond with the fixed answer shape (see "Response shape").

## Project layout

- Package: from the prompt; otherwise `com.example.<domain>`, where `<domain>` is the head noun (last word,
  singular, lowercase) of the **first noun phrase in the prompt that names what is being modelled**:
  "a domain model for a small library" → `library`, "a model for a bank account" → `account`,
  "Model a product inventory" → `inventory`, "An order has …" → `order`. Ignore the words "Java", "domain",
  "model". S-expression code always uses `com.example.sexpr`.
- Path: `src/main/java/<package path>/<Type>.java`; tests in `src/test/java/...` only if asked.
- One top-level type per file. No `package-info.java`, no `module-info.java` unless asked.
- Build file only if asked: then Maven `pom.xml` with `<maven.compiler.release>26</maven.compiler.release>`,
  `<project.build.sourceEncoding>UTF-8</project.build.sourceEncoding>`, and JUnit Jupiter if tests are asked.

## Language rules

- Target Java 26, **no preview or incubator features** (`--enable-preview`, Vector API, structured
  concurrency, …). Preview APIs change between releases, so code using them is not stable over time.
- Use: records, enums, sealed interfaces, `switch` expressions/statements with arrow `case`,
  pattern matching with record patterns, `List.of`/`List.copyOf`.
- Do not use: `var` (anywhere, including lambdas and record patterns), wildcard imports, static
  imports, Lombok or any annotation other than `@Override`, `@Serial` (and `@Test` in tests), reflection, `Optional`
  fields or parameters, `null` as a meaningful value, checked exceptions, inheritance between
  concrete classes, `protected`, streams, lambdas and method references (use enhanced `for` loops),
  `HashMap`/`HashSet`/`Map.of`/`Set.of` (iteration order is not stable — use `List`, or `TreeMap`
  wrapped in `Collections.unmodifiableSortedMap` when a map is truly required), `Math.random`,
  `System.currentTimeMillis`, `Instant.now`, default-locale formatting.
- `switch` over a sealed type or enum is exhaustive **without** `default`, so the compiler catches
  new cases. `default` appears only when switching over `char`, `String` or `int`.
- `case` order is the declaration order of the enum constants (or the alphabetical order of the sealed
  interface's records); cases that only throw are merged into one `case` placed last.
- Enum constants are in the order the prompt lists them; for token kinds see the parser reference.
- Domain checks (status, limits) use `if` statements, not `switch`.
- Braces on every `if`/`for`/`while`, even single-line bodies.
- No comments and no Javadoc unless the user asks; names carry the meaning. (Prose varies between
  runs far more than code does.)

## Type shape decision table

| The prompt describes… | Generate |
|---|---|
| A value with no identity (amount, email, SKU, coordinates) | `record` |
| An identifier of something | `record XId(String value)`, non-blank |
| A thing with identity and lifecycle (order, account) | `record` with an `XId id` first component; state changes return a new instance |
| A fixed set of states/kinds without data | `enum`, constants in the order the prompt lists them, `UPPER_SNAKE_CASE` |
| States where at least one carries data (a checked-out cart has a checkout date) | `sealed interface <Type>Status` with one nested `record` per state, named after the state in `PascalCase` (`Open()`, `CheckedOut(LocalDate checkedOutOn)`), alphabetical; never an enum plus a field that is empty in some states |
| Alternatives that carry different data | `sealed interface` with nested `record`s, alphabetical |
| Behaviour with mutable working state (lexer, parser) | `public final class` with a private constructor and `public static` entry points |
| Stateless helpers | `public final class` with a private no-arg constructor and `static` methods |
| Money | `record Money(BigDecimal amount, Currency currency)` exactly as in the reference |

All domain types are immutable. Collection components are `List<T>`, defensively copied with
`List.copyOf` in the compact constructor.

**References between types.** A type with its own `id` (an entity: `Book`, `Customer`, `Order`) is never held
inside another type; the other type holds its id instead, named after the id type in camelCase — `Loan(Isbn isbn,
LocalDate borrowedOn)`, `Order(..., CustomerId customerId, ...)`. Public methods take that id too, never the
entity: `borrow(Isbn isbn, LocalDate date)`, `returnBook(Isbn isbn)`. Value types (`Money`, `Sku`, `OrderLine`) are
held directly. Holding a whole entity copies a snapshot of it that silently goes stale, and choosing between the
two per run is exactly the kind of coin flip this skill removes.

## Naming rules

- Use the nouns and verbs of the prompt, in English, singular, `PascalCase` types, `camelCase` members.
  Expand abbreviations (`quantity`, not `qty`) unless the prompt's term is itself an abbreviation (`sku`).
- A type's name is the **full noun phrase** the prompt uses for it, never shortened or lengthened:
  "bank account" → `BankAccount`, "order line" → `OrderLine`, "member" → `Member`.
- Status/kind enums are `<Type>Status` / `<Type>Kind` (`BankAccountStatus`), constants as in the prompt.
- The identity component is always named `id`; its type is named after what the prompt calls the identifier
  (`Iban id`, `MemberId id`, `OrderId id`) and is a one-component record like `OrderId` in the reference.
- Plain names and labels (author names, tags) are `String`/`List<String>`, not their own records, unless the
  prompt gives them rules or attributes of their own.
- Creation factory: only when the prompt names the act of creation ("an order is opened", "a member joins",
  "an account is opened") — then a `public static` method named with that verb (`open`, `join`) that creates the
  initial state. Without such a verb there is no factory; callers use the canonical constructor. Value types
  never get factories. A status name (`OPEN`, `ACTIVE`) is not a creation verb. When refactoring existing code, that
  code counts as part of the prompt (see "Refactoring" below): a static factory it already has keeps its name, but a constructor that sets up
  initial state does **not** become a factory — callers pass the initial state to the canonical constructor.
- State transitions: the domain verb from the prompt (`pay()`, `cancel()`, `ship()`), returning the new instance.
- Collection changes: `addX(X x)`, `removeX(Key key)` using the index-loop idiom from the reference.
  When the prompt's verb is a Java keyword, append the object noun: "return a book" → `returnBook`.
- Behaviour lives on the type the prompt performs it on ("goods are received *by the warehouse*",
  "*a member* can borrow"), usually the aggregate root. Child records (`OrderLine`, `StockItem`, `Loan`) hold only
  validation and derived queries (`total()`, `isOverdue(...)`); the root builds replaced children with their
  canonical constructor.
- A parameter that carries an amount for a component is named after that component when it is an `int`
  (`int quantity` for `StockItem.quantity`) and is always `Money amount` when it is money (`deposit(Money amount)`,
  never `balance`); a date parameter is `date`.
- Inside an index loop, the first statement assigns the element to a local named with the singular of the
  collection (`StockItem item = newItems.get(index);`), and the body uses that local.
- Private `withX(...)` helpers exist only for a field that two or more methods replace; otherwise call the
  canonical constructor directly.
- Numeric limits from the prompt are `private static final int` constants named `MAX_`/`MIN_` + the counted noun
  phrase as written, minus the words "different", "distinct", "unique" and "separate"
  (`MAX_ACTIVE_LOANS = 3` for "fewer than 3 active loans", `MAX_LINES = 10` for "at most 10 lines",
  `MAX_SKUS = 100` for "at most 100 different SKUs"). Error messages use the same phrase in lowercase.
  A limit on a collection is always enforced in **both** places, as `Order` does with `MAX_LINES`: as a state rule
  in the method that adds (`>=` before adding, `IllegalStateException`, the prompt's phrase) and as an invariant in
  the compact constructor (`size() > MAX_X`, `IllegalArgumentException("x must have at most " + MAX_X + "
  elements")`), so no instance can exist that breaks it, however it was built.
- Other numbers from the prompt (periods, rates, fees) are `private static final` constants too, named
  `<SUBJECT>_<UNIT>`: the noun the sentence is about, then the plural unit — "a loan is due 21 days after…" →
  `LOAN_DAYS = 21`, "a reservation expires after 15 minutes" → `RESERVATION_MINUTES = 15`. Use `int` for counts of
  days or units, `BigDecimal` (via `new BigDecimal("…")`) for rates. Never a constant for something the prompt gives
  as data rather than a rule: a currency ("prices are in EUR"), a country, a default name. Those are components or
  parameters (`Currency currency`, as in `Order`), so the caller passes `EUR`.
- A date stored on a record is named `<pastParticiple>On` after the event it records (`borrowedOn`, `openedOn`,
  `checkedOutOn`), typed `LocalDate`; an `Instant` is `<pastParticiple>At`. A date the prompt names with its own noun
  ("due date", "expiry date") is that noun in camelCase (`dueDate()`), and is a derived query when it can be computed
  from other components. A date **parameter** is always `date`.
- Queries: `isX()`/`hasX()` for booleans; plain nouns for derived values (`total()`), never `getX()`.
- A collection is named with the plural of the last word of its element type (`List<OrderLine> lines`);
  its loop variable is the singular (`for (OrderLine line : lines)`); a modified copy is `newLines`.
- Other locals and parameters: the type name in camelCase (`Token token`, `Money other` for the
  second operand of a binary operation); accumulators are named after the result (`total`);
  index loops use `index`; a `StringBuilder` is `output` (or `value` while building a literal).

## Refactoring

When rewriting existing code into this style, the existing code is part of the prompt, so its names are the
prompt's nouns:

- Field, parameter and record-component names stay as the original has them (`price` stays `price`, even though the
  reference `OrderLine` says `unitPrice`), except where they break a rule above: abbreviations are expanded
  (`qty` → `quantity`), and a field that becomes a record of its own is named after the new type.
- Method names follow the rules above, not the original: getters lose `get` (`getTotal()` → `total()`), and
  collection changes become `addX`/`removeX` (`add` → `addLine`).
- Type and package names stay as the original has them.
- Behaviour the original has is kept; behaviour it lacks is added only where a rule above requires it. Two rules
  always apply: every state transition and every collection change checks the state it needs (as every method of
  `Order` calls `requireStatus`), even where the original did not, so a checked-out cart cannot be checked out
  again; and a lookup by key that finds nothing throws the "item not found" error instead of doing nothing.

## Member order (inside every type)

1. Static constants (`@Serial serialVersionUID` first), then instance fields in constructor order.
2. Compact or regular constructors.
3. Public static factories / entry points, in the order the prompt mentions them.
4. Public instance methods, **alphabetical**.
5. Private methods in depth-first call order: walk the bodies above top to bottom; at the first call
   to a private method not yet placed, place it next, then walk its body the same way before continuing
   (`Lexer`: `tokenizeAll`, `skipWhitespaceAndComments`, `skipLine`, `nextToken`, …).
6. Nested types (records inside a sealed interface), **alphabetical**.

Record components follow the prompt's order, except that an `id` component always comes first.

## Validation and errors (fixed message templates)

What to validate is fixed too, because each extra check a run invents on its own is a difference between runs.
In domain models, check exactly these and nothing else:

1. Every reference component and public-method parameter is non-null.
2. Every `String` component is non-blank (ids, names, titles, labels).
3. Every `Money` parameter and every `int` quantity parameter **of an operation** must be positive, whatever it is
   named (`deposit(Money amount)`, `receive(Sku sku, int quantity)`, `addLine(Sku sku, int quantity, Money price)`),
   so a negative argument cannot reverse the operation: `"<parameter> must be positive"`, checked right after the
   null checks and before the state check. `Money` parameters use `isPositive()`, which `Money` then needs. When the
   operation stores the value in a child record component that the prompt gives no rule of its own (a cart line's
   `quantity` and `price`), that record's compact constructor checks the same rule with the same message, so the
   record cannot be built invalid either. A component with its own rule in the prompt keeps only that rule (a stock
   item's quantity "is never negative", so `StockItem` checks `quantity < 0`, and zero stays allowed).
4. Every rule the prompt states (limits, "never negative", "greater than zero", required state). Write each check
   as the direct negation of the prompt's wording, never as an equivalent that only holds because of another rule:
   "can be closed with a zero balance" → `if (!balance.isZero())`, not `if (balance.isPositive())`, even though the
   balance can never be negative.
5. Currency agreement between `Money` values, checked exactly once. `Money.add` and `Money.subtract` already check
   it, so an operation that passes the argument straight into them (`deposit`, `withdraw`) adds no check of its own.
   An operation checks it itself only when it stores the `Money` without doing arithmetic on it first
   (`Order.addLine` storing a line, `Cart.addLine` storing a price), using the "another currency" template.

Do not add anything else, even when it seems prudent: no format or checksum validation (IBAN, ISBN, email), no
length limits, no trimming or case normalisation, no overflow guards, no date-ordering checks, no rejecting a
repeated element unless the prompt forbids it. If the prompt implies a rule that is not in this list, implement it
only when the sentence states it.

Validate in the compact constructor in three passes: null checks (component order), then value checks
(component order), then defensive copies (`List.copyOf`, component order). Do not validate list elements
beyond what `List.copyOf` does (it rejects null elements); element rules belong in the element's own type.

```java
Objects.requireNonNull(name, "name");
if (name.isBlank()) {
    throw new IllegalArgumentException("name must not be blank");
}
```

| Rule | Message |
|---|---|
| null | `Objects.requireNonNull(x, "x")` |
| blank string | `"x must not be blank"` |
| `> 0` | `"x must be positive"` |
| `>= 0` | `"x must not be negative"` |
| range | `"x must be between MIN and MAX"` |
| non-empty list | `"x must not be empty"` (via `x.isEmpty()`) |
| list size limit | `"x must have at most " + MAX_X + " elements"` |
| limit reached (state rule) | `IllegalStateException("<entity> must have at most " + MAX_X + " <noun phrase>")`, checked with `>=` before adding |
| item not found | `IllegalStateException("<entity> must have a <item> for " + key)` |
| `Money` argument in another currency (only where the argument is stored, not passed to `Money` arithmetic; see validation rule 5) | `IllegalArgumentException("<parameter> currency must be " + currency)`, named after the parameter whose currency is checked (`line currency…` in `Order.addLine(OrderLine line)`, `price currency…` for `Money price`) |
| subtraction would go below zero | `IllegalStateException("<component> must not become negative")`, checked in the operation before building the new instance (`"balance must not become negative"`, `"quantity must not become negative"`) |
| wrong state (enum status) | `IllegalStateException("<entity> must be " + expected + " but was " + status)` via a private `requireStatus(...)` |
| wrong state (sealed status) | `IllegalStateException("<entity> must be <state in lowercase words> but was " + status)` via a private `require<State>()` per required state (`requireOpen()`), checked with `instanceof` |
| other domain rule | `IllegalStateException("<entity> must <rule>")` |

`<entity>` is the type name in lowercase words (`BankAccount` → `bank account`); `<component>` is the component name.
Only primitives are not null-checked. Method parameters of public methods are null-checked the
same way at the top of the method.

## Formatting

4 spaces, no tabs, max line length 120, K&R braces, one blank line between members, a blank line
after the class/interface header line when the body is non-empty, no blank line before a closing
brace, one statement per line, imports sorted alphabetically (all `java.*` imports are a single
block), a single trailing newline. Break long boolean chains before the operator with 8-space
continuation indent, as in `Lexer.isDelimiter` in the parser reference.

## Response shape

The response varies between runs far more than the code does, so its shape is fixed too.

**When the files were written to disk** (the normal case in a coding agent):

1. One sentence naming the package and the number of files.
2. The file paths, one per line, in alphabetical order by file name. Do not paste the code: the user already has it.
3. One line with the checker result and the compile result (`javac --release 26: no errors or warnings`, or why it
   was not compiled).
4. Only when the user reported bugs: one line per reported bug, in the order the user named them, saying what caused
   it and what replaced it (`Summary order: lines were in a HashMap; they are now a List in insertion order.`).
   Nothing else about internals.
5. Only when the work deleted a file of the user's (the original a refactor replaces): one line naming it, e.g.
   `Deleted Cart.java from the project root.` Only when something is left for the user to finish (a delete or a
   command that was blocked): one line saying exactly what, e.g. `Delete Cart.java in the project root; removing it
   was blocked.`
6. For a refactor only: a list of the public API changes callers must make (renamed or removed methods, changed
   parameter or return types, new constructor arguments, calls that now throw where they did nothing before), one
   per line, and nothing about internals.

**When no files were written**, replace step 2 with each file in alphabetical order: its path as a heading, then the
complete file in a ```java block.

Nothing else unless the user asked for an explanation: no design notes, no "choices I made", no summary of how the
model works, no "possible improvements" or alternatives.

Every part is plain lines: no headings, no bold or italic labels, no nested bullets. Each bug or API change is one
line, however much it changes (`add(String, int, double)` → `addLine(Sku, int, Money)`; throws on a non-positive
quantity or price or another currency). The API-change list may start with the single line `API changes:`.
