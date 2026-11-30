package com.example.cart;

import java.time.LocalDate;
import java.util.*;
import java.util.stream.Collectors;

public class Cart {
    // cart id
    private String id;
    private Map<String, Integer> quantities = new HashMap<>();
    private Map<String, Double> prices = new HashMap<>();
    private String status = "OPEN";
    private LocalDate checkedOutOn;

    public Cart(String id) {
        this.id = id;
    }

    public String getId() { return id; }

    public String getStatus() { return status; }

    public LocalDate getCheckedOutOn() { return checkedOutOn; }

    public void add(String sku, int qty, double price) {
        if (!status.equals("OPEN")) throw new RuntimeException("closed");
        var current = quantities.getOrDefault(sku, 0);
        quantities.put(sku, current + qty);
        prices.put(sku, price);
    }

    public void remove(String sku) {
        quantities.remove(sku);
        prices.remove(sku);
    }

    public double getTotal() {
        return quantities.entrySet().stream()
                .mapToDouble(e -> e.getValue() * prices.get(e.getKey()))
                .sum();
    }

    public String summary() {
        return quantities.keySet().stream()
                .map(sku -> sku + " x" + quantities.get(sku) + " @ " + prices.get(sku))
                .collect(Collectors.joining(", "));
    }

    public void checkout() {
        if (quantities.isEmpty()) throw new RuntimeException("empty cart");
        status = "CHECKED_OUT";
        checkedOutOn = LocalDate.now();
    }
}
