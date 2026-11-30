# Reference: S-expression parsing

Template for every Lisp-like / S-expression task. The reference files below are the **canonical base**:
always generate all six of `Expr`, `Lexer`, `ParseException`, `Parser`, `Token`, `TokenKind`, with every
feature they have (`;` line comments, the four string escapes, `parse` and `parseAll`) — even when the
prompt does not mention those features. Features are only ever added to the base, never removed, because
"which base features did this prompt imply?" is a judgement call, and judgement calls are where runs diverge.
Add `Printer` only when the prompt asks to print, format, serialize, pretty-print or round-trip expressions.

## The prompt this answers

> Write a parser for S-expressions with lists, symbols, integers and strings (with escapes),
> `;` line comments, good error messages with offsets, and a printer.

## Decisions to notice

- Two phases: `Lexer.tokenize(String) -> List<Token>` ending with an `END` token, then a recursive-descent `Parser`.
- Hand-written character loops; no regular expressions, no parser libraries.
- The AST is a sealed interface with nested records, alphabetical: `IntegerLiteral`, `ListExpr`, `StringLiteral`, `Symbol`.
  Names avoid clashes with `java.lang` (`Integer`, `String`, `Number`, `Boolean`).
- `TokenKind` order: punctuation in the order `nextToken` checks it, then atom kinds alphabetically, `END` last.
- `switch` cases follow the declaration order of the enum (or the alphabetical order of the sealed records);
  cases that only throw are merged into one `case` placed last.
- Atom classification lives in `atomKind(String)`: one `if` per atom kind, alphabetical, `SYMBOL` as the fallback.
- Integers are `long`; overflow is a `ParseException`, not a silent wrap.
- One unchecked `ParseException(String message, int offset)`; messages are `"Unexpected 'x' at offset N"`,
  `"Unexpected end of input at offset N"`, `"Unterminated string at offset N"`, `"Invalid escape '\q' at offset N"`,
  `"Integer out of range '...' at offset N"`.
- `Parser.parse` reads exactly one expression and rejects trailing input; `Parser.parseAll` reads zero or more.

## Extension catalog (apply exactly; only the ones the prompt asks for)

**Booleans `#t` / `#f`**
- `TokenKind`: add `BOOLEAN` (atom kinds are alphabetical: `BOOLEAN, INTEGER, STRING, SYMBOL`).
- `Expr`: add `record BooleanLiteral(boolean value) implements Expr { }` (first, alphabetically).
- `Lexer.atomKind`: first `if (isBoolean(text)) { return TokenKind.BOOLEAN; }`; add
  `private static boolean isBoolean(String text) { return text.equals("#t") || text.equals("#f"); }` directly before `isInteger`.
- `Parser.parseExpr`: `case BOOLEAN -> new Expr.BooleanLiteral(token.text().equals("#t"));`
- `Printer.append` (if present): `case Expr.BooleanLiteral(boolean value) -> output.append(value ? "#t" : "#f");`

**Quote `'x` → `(quote x)`**
- `TokenKind`: add `QUOTE` directly after `RIGHT_PAREN` (it is punctuation).
- `Lexer.nextToken`: `case '\'' -> singleCharacter(TokenKind.QUOTE);` after the `')'` case;
  `Lexer.isDelimiter`: add `|| character == '\''` after the `')'` line.
- `Parser.parseExpr`: `case QUOTE -> parseQuoted();` and, directly before `parseInteger` (depth-first call order):

```java
    private Expr parseQuoted() {
        Expr quoted = parseExpr();
        return new Expr.ListExpr(List.of(new Expr.Symbol("quote"), quoted));
    }
```

With both extensions `TokenKind` is `LEFT_PAREN, RIGHT_PAREN, QUOTE, BOOLEAN, INTEGER, STRING, SYMBOL, END` and
`parseExpr` lists `LEFT_PAREN, QUOTE, BOOLEAN, INTEGER, STRING, SYMBOL`, then `case RIGHT_PAREN, END -> throw unexpected(token);`.

**Anything else** (decimals, characters, keywords, vectors, dotted pairs): follow the same recipe — a
`TokenKind` constant in its group, an `isX` + `if` in `atomKind` (or a `case` in `nextToken` for punctuation),
a record in `Expr`, a `case` in `parseExpr` and `Printer.append`.

**Evaluator** (only when asked): `public final class Evaluator` with
`public static Expr evaluate(Expr expr, Environment environment)`, a `switch (expr)` with record patterns,
special forms dispatched by a `switch` on the symbol name `String` (with `default` for function application),
errors as `EvaluationException(String message)` extends `RuntimeException`. `Environment` is an immutable
`final class` wrapping a `SortedMap<String, Expr>`, with `lookup(String name)` (throws
`EvaluationException("Unbound symbol '" + name + "'")`) and `define(String name, Expr value)` returning a new `Environment`.

## Files

### `src/main/java/com/example/sexpr/Expr.java`

```java
package com.example.sexpr;

import java.util.List;
import java.util.Objects;

public sealed interface Expr {

    record IntegerLiteral(long value) implements Expr {
    }

    record ListExpr(List<Expr> elements) implements Expr {

        public ListExpr {
            Objects.requireNonNull(elements, "elements");
            elements = List.copyOf(elements);
        }
    }

    record StringLiteral(String value) implements Expr {

        public StringLiteral {
            Objects.requireNonNull(value, "value");
        }
    }

    record Symbol(String name) implements Expr {

        public Symbol {
            Objects.requireNonNull(name, "name");
            if (name.isBlank()) {
                throw new IllegalArgumentException("name must not be blank");
            }
        }
    }
}
```

### `src/main/java/com/example/sexpr/Lexer.java`

```java
package com.example.sexpr;

import java.util.ArrayList;
import java.util.List;
import java.util.Objects;

public final class Lexer {

    private final String input;
    private int position;

    private Lexer(String input) {
        this.input = input;
    }

    public static List<Token> tokenize(String input) {
        Objects.requireNonNull(input, "input");
        return new Lexer(input).tokenizeAll();
    }

    private List<Token> tokenizeAll() {
        List<Token> tokens = new ArrayList<>();
        skipWhitespaceAndComments();
        while (position < input.length()) {
            tokens.add(nextToken());
            skipWhitespaceAndComments();
        }
        tokens.add(new Token(TokenKind.END, "", position));
        return List.copyOf(tokens);
    }

    private void skipWhitespaceAndComments() {
        while (position < input.length()) {
            char current = input.charAt(position);
            if (Character.isWhitespace(current)) {
                position++;
            } else if (current == ';') {
                skipLine();
            } else {
                return;
            }
        }
    }

    private void skipLine() {
        while (position < input.length() && input.charAt(position) != '\n') {
            position++;
        }
    }

    private Token nextToken() {
        char current = input.charAt(position);
        return switch (current) {
            case '(' -> singleCharacter(TokenKind.LEFT_PAREN);
            case ')' -> singleCharacter(TokenKind.RIGHT_PAREN);
            case '"' -> stringLiteral();
            default -> atom();
        };
    }

    private Token singleCharacter(TokenKind kind) {
        Token token = new Token(kind, input.substring(position, position + 1), position);
        position++;
        return token;
    }

    private Token stringLiteral() {
        int start = position;
        position++;
        StringBuilder value = new StringBuilder();
        while (position < input.length()) {
            char current = input.charAt(position);
            if (current == '"') {
                position++;
                return new Token(TokenKind.STRING, value.toString(), start);
            }
            if (current == '\\') {
                value.append(escapedCharacter());
            } else {
                value.append(current);
                position++;
            }
        }
        throw new ParseException("Unterminated string", start);
    }

    private char escapedCharacter() {
        int start = position;
        position++;
        if (position >= input.length()) {
            throw new ParseException("Unterminated string", start);
        }
        char escaped = input.charAt(position);
        position++;
        return switch (escaped) {
            case '"' -> '"';
            case '\\' -> '\\';
            case 'n' -> '\n';
            case 't' -> '\t';
            default -> throw new ParseException("Invalid escape '\\" + escaped + "'", start);
        };
    }

    private Token atom() {
        int start = position;
        while (position < input.length() && !isDelimiter(input.charAt(position))) {
            position++;
        }
        String text = input.substring(start, position);
        return new Token(atomKind(text), text, start);
    }

    private static boolean isDelimiter(char character) {
        return Character.isWhitespace(character)
                || character == '('
                || character == ')'
                || character == '"'
                || character == ';';
    }

    private static TokenKind atomKind(String text) {
        if (isInteger(text)) {
            return TokenKind.INTEGER;
        }
        return TokenKind.SYMBOL;
    }

    private static boolean isInteger(String text) {
        int start = text.startsWith("-") || text.startsWith("+") ? 1 : 0;
        if (start == text.length()) {
            return false;
        }
        for (int index = start; index < text.length(); index++) {
            if (!Character.isDigit(text.charAt(index))) {
                return false;
            }
        }
        return true;
    }
}
```

### `src/main/java/com/example/sexpr/ParseException.java`

```java
package com.example.sexpr;

import java.io.Serial;

public final class ParseException extends RuntimeException {

    @Serial
    private static final long serialVersionUID = 1L;

    private final int offset;

    public ParseException(String message, int offset) {
        super(message + " at offset " + offset);
        this.offset = offset;
    }

    public int offset() {
        return offset;
    }
}
```

### `src/main/java/com/example/sexpr/Parser.java`

```java
package com.example.sexpr;

import java.util.ArrayList;
import java.util.List;
import java.util.Objects;

public final class Parser {

    private final List<Token> tokens;
    private int position;

    private Parser(List<Token> tokens) {
        this.tokens = tokens;
    }

    public static Expr parse(String input) {
        Objects.requireNonNull(input, "input");
        Parser parser = new Parser(Lexer.tokenize(input));
        Expr expr = parser.parseExpr();
        parser.expect(TokenKind.END);
        return expr;
    }

    public static List<Expr> parseAll(String input) {
        Objects.requireNonNull(input, "input");
        Parser parser = new Parser(Lexer.tokenize(input));
        List<Expr> exprs = new ArrayList<>();
        while (parser.peek().kind() != TokenKind.END) {
            exprs.add(parser.parseExpr());
        }
        return List.copyOf(exprs);
    }

    private Expr parseExpr() {
        Token token = advance();
        return switch (token.kind()) {
            case LEFT_PAREN -> parseListRest();
            case INTEGER -> parseInteger(token);
            case STRING -> new Expr.StringLiteral(token.text());
            case SYMBOL -> new Expr.Symbol(token.text());
            case RIGHT_PAREN, END -> throw unexpected(token);
        };
    }

    private Token advance() {
        Token token = tokens.get(position);
        if (token.kind() != TokenKind.END) {
            position++;
        }
        return token;
    }

    private Expr parseListRest() {
        List<Expr> elements = new ArrayList<>();
        while (peek().kind() != TokenKind.RIGHT_PAREN) {
            if (peek().kind() == TokenKind.END) {
                throw unexpected(peek());
            }
            elements.add(parseExpr());
        }
        advance();
        return new Expr.ListExpr(elements);
    }

    private Token peek() {
        return tokens.get(position);
    }

    private static ParseException unexpected(Token token) {
        String description = token.kind() == TokenKind.END ? "end of input" : "'" + token.text() + "'";
        return new ParseException("Unexpected " + description, token.offset());
    }

    private static Expr parseInteger(Token token) {
        try {
            return new Expr.IntegerLiteral(Long.parseLong(token.text()));
        } catch (NumberFormatException exception) {
            throw new ParseException("Integer out of range '" + token.text() + "'", token.offset());
        }
    }

    private void expect(TokenKind kind) {
        Token token = advance();
        if (token.kind() != kind) {
            throw unexpected(token);
        }
    }
}
```

### `src/main/java/com/example/sexpr/Printer.java`

```java
package com.example.sexpr;

import java.util.List;
import java.util.Objects;

public final class Printer {

    private Printer() {
    }

    public static String print(Expr expr) {
        Objects.requireNonNull(expr, "expr");
        StringBuilder output = new StringBuilder();
        append(output, expr);
        return output.toString();
    }

    private static void append(StringBuilder output, Expr expr) {
        switch (expr) {
            case Expr.IntegerLiteral(long value) -> output.append(value);
            case Expr.ListExpr(List<Expr> elements) -> appendList(output, elements);
            case Expr.StringLiteral(String value) -> appendString(output, value);
            case Expr.Symbol(String name) -> output.append(name);
        }
    }

    private static void appendList(StringBuilder output, List<Expr> elements) {
        output.append('(');
        for (int index = 0; index < elements.size(); index++) {
            if (index > 0) {
                output.append(' ');
            }
            append(output, elements.get(index));
        }
        output.append(')');
    }

    private static void appendString(StringBuilder output, String value) {
        output.append('"');
        for (int index = 0; index < value.length(); index++) {
            char current = value.charAt(index);
            switch (current) {
                case '"' -> output.append("\\\"");
                case '\\' -> output.append("\\\\");
                case '\n' -> output.append("\\n");
                case '\t' -> output.append("\\t");
                default -> output.append(current);
            }
        }
        output.append('"');
    }
}
```

### `src/main/java/com/example/sexpr/Token.java`

```java
package com.example.sexpr;

import java.util.Objects;

public record Token(TokenKind kind, String text, int offset) {

    public Token {
        Objects.requireNonNull(kind, "kind");
        Objects.requireNonNull(text, "text");
        if (offset < 0) {
            throw new IllegalArgumentException("offset must not be negative");
        }
    }
}
```

### `src/main/java/com/example/sexpr/TokenKind.java`

```java
package com.example.sexpr;

public enum TokenKind {
    LEFT_PAREN,
    RIGHT_PAREN,
    INTEGER,
    STRING,
    SYMBOL,
    END
}
```
