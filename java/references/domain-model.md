# Reference: domain model

Template for every domain-model task. Copy its structure literally; change only what the prompt changes.

## The prompt this answers

> An order has an id, a customer id, a currency, order lines and a status (open, paid, cancelled).
> An order is opened for a customer in a currency and starts without lines.
> A line has a SKU, a quantity greater than zero and a positive unit price.
> While the order is open, lines can be added (at most 10 lines) and removed by SKU.
> An open order with at least one line can be paid. An open order can be cancelled.
> The order can compute its total.

## Decisions to notice

- IDs are one-component records (`CustomerId`, `OrderId`, `Sku`) — identical except for the name.
  The identity component of `Order` is named `id` and comes first.
- `Order.open(...)` exists because the prompt names the creation verb ("is opened"). Without such a verb
  there is no factory and callers use the canonical constructor.
- `Order` is an immutable record; `addLine`, `cancel`, `pay`, `removeLine` return new instances.
- Public methods are alphabetical (`addLine`, `cancel`, `pay`, `removeLine`, `total`); private helpers follow in order
  of first use (`requireStatus`, `withLines`, `withStatus`).
- `withLines` and `withStatus` exist because each of those fields is replaced by two methods. A field replaced by
  only one method is replaced by calling the constructor directly.
- The limit "at most 10 lines" is the constant `MAX_LINES`, enforced both as a state rule in `addLine` and as an
  invariant in the compact constructor.
- Removing by key is the index loop in `removeLine`: copy, find the first match, remove it, return; throw after the loop.
- `Money` normalises scale to the currency's fraction digits so that `equals` is stable
  (`2.5` and `2.50` become the same value); sign rules live where they belong (`OrderLine`).
- Accumulation uses an enhanced `for` loop, not a stream.
- Only members that the prompt needs exist: `Money` has `add`, `isPositive`, `multiply`, `zero`, nothing more.
  When another model needs `subtract` or `isNegative`, they are written in the same style
  (`subtract` reuses `requireSameCurrency`; `isNegative` is `amount.signum() < 0`).

## Files

### `src/main/java/com/example/order/CustomerId.java`

```java
package com.example.order;

import java.util.Objects;

public record CustomerId(String value) {

    public CustomerId {
        Objects.requireNonNull(value, "value");
        if (value.isBlank()) {
            throw new IllegalArgumentException("value must not be blank");
        }
    }
}
```

### `src/main/java/com/example/order/Money.java`

```java
package com.example.order;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.Currency;
import java.util.Objects;

public record Money(BigDecimal amount, Currency currency) {

    public Money {
        Objects.requireNonNull(amount, "amount");
        Objects.requireNonNull(currency, "currency");
        amount = amount.setScale(currency.getDefaultFractionDigits(), RoundingMode.UNNECESSARY);
    }

    public static Money zero(Currency currency) {
        return new Money(BigDecimal.ZERO, currency);
    }

    public Money add(Money other) {
        Objects.requireNonNull(other, "other");
        requireSameCurrency(other);
        return new Money(amount.add(other.amount), currency);
    }

    public boolean isPositive() {
        return amount.signum() > 0;
    }

    public Money multiply(int factor) {
        return new Money(amount.multiply(BigDecimal.valueOf(factor)), currency);
    }

    private void requireSameCurrency(Money other) {
        if (!currency.equals(other.currency)) {
            throw new IllegalArgumentException("currency must be " + currency + " but was " + other.currency);
        }
    }
}
```

### `src/main/java/com/example/order/Order.java`

```java
package com.example.order;

import java.util.ArrayList;
import java.util.Currency;
import java.util.List;
import java.util.Objects;

public record Order(OrderId id, CustomerId customerId, Currency currency, List<OrderLine> lines, OrderStatus status) {

    private static final int MAX_LINES = 10;

    public Order {
        Objects.requireNonNull(id, "id");
        Objects.requireNonNull(customerId, "customerId");
        Objects.requireNonNull(currency, "currency");
        Objects.requireNonNull(lines, "lines");
        Objects.requireNonNull(status, "status");
        if (lines.size() > MAX_LINES) {
            throw new IllegalArgumentException("lines must have at most " + MAX_LINES + " elements");
        }
        lines = List.copyOf(lines);
    }

    public static Order open(OrderId id, CustomerId customerId, Currency currency) {
        return new Order(id, customerId, currency, List.of(), OrderStatus.OPEN);
    }

    public Order addLine(OrderLine line) {
        Objects.requireNonNull(line, "line");
        requireStatus(OrderStatus.OPEN);
        if (lines.size() >= MAX_LINES) {
            throw new IllegalStateException("order must have at most " + MAX_LINES + " lines");
        }
        if (!line.unitPrice().currency().equals(currency)) {
            throw new IllegalArgumentException("line currency must be " + currency);
        }
        List<OrderLine> newLines = new ArrayList<>(lines);
        newLines.add(line);
        return withLines(newLines);
    }

    public Order cancel() {
        requireStatus(OrderStatus.OPEN);
        return withStatus(OrderStatus.CANCELLED);
    }

    public Order pay() {
        requireStatus(OrderStatus.OPEN);
        if (lines.isEmpty()) {
            throw new IllegalStateException("order must have at least one line");
        }
        return withStatus(OrderStatus.PAID);
    }

    public Order removeLine(Sku sku) {
        Objects.requireNonNull(sku, "sku");
        requireStatus(OrderStatus.OPEN);
        List<OrderLine> newLines = new ArrayList<>(lines);
        for (int index = 0; index < newLines.size(); index++) {
            OrderLine line = newLines.get(index);
            if (line.sku().equals(sku)) {
                newLines.remove(index);
                return withLines(newLines);
            }
        }
        throw new IllegalStateException("order must have a line for " + sku);
    }

    public Money total() {
        Money total = Money.zero(currency);
        for (OrderLine line : lines) {
            total = total.add(line.total());
        }
        return total;
    }

    private void requireStatus(OrderStatus expected) {
        if (status != expected) {
            throw new IllegalStateException("order must be " + expected + " but was " + status);
        }
    }

    private Order withLines(List<OrderLine> newLines) {
        return new Order(id, customerId, currency, newLines, status);
    }

    private Order withStatus(OrderStatus newStatus) {
        return new Order(id, customerId, currency, lines, newStatus);
    }
}
```

### `src/main/java/com/example/order/OrderId.java`

```java
package com.example.order;

import java.util.Objects;

public record OrderId(String value) {

    public OrderId {
        Objects.requireNonNull(value, "value");
        if (value.isBlank()) {
            throw new IllegalArgumentException("value must not be blank");
        }
    }
}
```

### `src/main/java/com/example/order/OrderLine.java`

```java
package com.example.order;

import java.util.Objects;

public record OrderLine(Sku sku, int quantity, Money unitPrice) {

    public OrderLine {
        Objects.requireNonNull(sku, "sku");
        Objects.requireNonNull(unitPrice, "unitPrice");
        if (quantity <= 0) {
            throw new IllegalArgumentException("quantity must be positive");
        }
        if (!unitPrice.isPositive()) {
            throw new IllegalArgumentException("unitPrice must be positive");
        }
    }

    public Money total() {
        return unitPrice.multiply(quantity);
    }
}
```

### `src/main/java/com/example/order/OrderStatus.java`

```java
package com.example.order;

public enum OrderStatus {
    OPEN,
    PAID,
    CANCELLED
}
```

### `src/main/java/com/example/order/Sku.java`

```java
package com.example.order;

import java.util.Objects;

public record Sku(String value) {

    public Sku {
        Objects.requireNonNull(value, "value");
        if (value.isBlank()) {
            throw new IllegalArgumentException("value must not be blank");
        }
    }
}
```
