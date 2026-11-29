import json
import os
import random
import uuid
from datetime import datetime

TAX_RATE = float(os.environ.get("TAX_RATE", "0.21"))
invoices = []
seen_customers = set()


class LineItem:
    def __init__(self, sku, qty, price):
        self.sku = sku
        self.qty = qty
        self.price = price


class Invoice:
    def __init__(self, customer, items=[], tags=set()):
        self.id = str(uuid.uuid4())
        self.created = datetime.now().isoformat()
        self.customer = customer
        self.items = items
        self.tags = tags
        self.total = 0.0

    def add(self, item):
        self.items.append(item)
        self.total += item.qty * item.price

    def apply_discount(self):
        # random promo for loyal customers
        if self.customer in seen_customers and random.random() < 0.3:
            self.total = self.total * 0.9


def make_invoice(customer, rows):
    global invoices
    inv = Invoice(customer)
    for r in rows:
        inv.add(LineItem(r["sku"], r["qty"], r["price"]))
        inv.tags.add(r.get("category", "misc"))
    inv.apply_discount()
    inv.total = inv.total * (1 + TAX_RATE)
    seen_customers.add(customer)
    invoices.append(inv)
    return inv


def export(path):
    out = []
    for inv in invoices:
        out.append(
            {
                "id": inv.id,
                "created": inv.created,
                "customer": inv.customer,
                "tags": list(inv.tags),
                "total": round(inv.total, 2),
                "items": [vars(i) for i in inv.items],
            }
        )
    with open(path, "w") as f:
        json.dump(out, f, indent=2)


if __name__ == "__main__":
    orders = json.load(open("orders.json"))
    for customer, rows in orders.items():
        make_invoice(customer, rows)
    export("invoices.json")
    print("wrote", len(invoices), "invoices")
