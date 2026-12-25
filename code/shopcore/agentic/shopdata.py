"""Seeded mini-shop shared by every tool surface (SQLite file), plus the oracle that computes the right answer.

The pricing rule is ShopCore's, simplified: per line, list price x qty, minus the category promotion,
minus the customer's loyalty-tier discount, plus sales tax for (region, tax class) on the discounted amount.
"""
from __future__ import annotations

import random
import sqlite3

REGIONS = ["IL", "WA", "TX", "NY", "CA"]
TAX_BP = {("IL", "STANDARD"): 625, ("IL", "REDUCED"): 100, ("WA", "STANDARD"): 650, ("WA", "REDUCED"): 0,
          ("TX", "STANDARD"): 625, ("TX", "REDUCED"): 0, ("NY", "STANDARD"): 400, ("NY", "REDUCED"): 0,
          ("CA", "STANDARD"): 725, ("CA", "REDUCED"): 0}
TIER_PCT = {"BRONZE": 0, "SILVER": 5, "GOLD": 10}
CATEGORIES = ["shoes", "jackets", "bags", "hats", "books", "toys", "kitchen", "garden"]


def line_total(price_cents: int, qty: int, promo_pct: int, tier_pct: int, tax_bp: int) -> int:
    net = price_cents * qty * (100 - promo_pct) * (100 - tier_pct) / 10000
    return round(net * (10000 + tax_bp) / 10000)


def build(path: str, seed: int = 11) -> None:
    rng = random.Random(seed)
    con = sqlite3.connect(path)
    con.executescript("""
    DROP TABLE IF EXISTS customers; DROP TABLE IF EXISTS variants; DROP TABLE IF EXISTS promos;
    DROP TABLE IF EXISTS stock; DROP TABLE IF EXISTS carts; DROP TABLE IF EXISTS cart_lines;
    DROP TABLE IF EXISTS orders; DROP TABLE IF EXISTS order_lines; DROP TABLE IF EXISTS reservations;
    DROP TABLE IF EXISTS payments; DROP TABLE IF EXISTS notifications; DROP TABLE IF EXISTS shipments;
    CREATE TABLE customers(id INTEGER PRIMARY KEY, tier TEXT, region TEXT);
    CREATE TABLE variants(id INTEGER PRIMARY KEY, name TEXT, category TEXT, tax_class TEXT, price_cents INTEGER);
    CREATE TABLE promos(category TEXT PRIMARY KEY, pct INTEGER, expired_pct INTEGER);
    CREATE TABLE stock(variant_id INTEGER PRIMARY KEY, on_hand INTEGER);
    CREATE TABLE carts(id INTEGER PRIMARY KEY, customer_id INTEGER);
    CREATE TABLE cart_lines(cart_id INTEGER, variant_id INTEGER, qty INTEGER);
    CREATE TABLE orders(id INTEGER PRIMARY KEY AUTOINCREMENT, ref TEXT, customer_id INTEGER, total_cents INTEGER, status TEXT);
    CREATE TABLE order_lines(order_id INTEGER, variant_id INTEGER, qty INTEGER);
    CREATE TABLE reservations(ref TEXT, variant_id INTEGER, qty INTEGER, applied INTEGER);
    CREATE TABLE payments(ref TEXT, customer_id INTEGER, amount_cents INTEGER);
    CREATE TABLE notifications(order_id INTEGER);
    CREATE TABLE shipments(order_id INTEGER);
    """)
    for c in range(1, 121):
        con.execute("INSERT INTO customers VALUES (?,?,?)", (c, rng.choice(list(TIER_PCT)), rng.choice(REGIONS)))
    for v in range(1, 301):
        cat = rng.choice(CATEGORIES)
        con.execute("INSERT INTO variants VALUES (?,?,?,?,?)",
                    (v, f"{cat} item {v}", cat, rng.choice(["STANDARD", "STANDARD", "REDUCED"]), rng.randrange(500, 20000, 5)))
        con.execute("INSERT INTO stock VALUES (?,?)", (v, 10_000))
    for cat in CATEGORIES:
        pct = rng.choice([0, 5, 10, 15, 20])
        con.execute("INSERT INTO promos VALUES (?,?,?)", (cat, pct, pct + 10))
    for cart in range(1, 401):
        con.execute("INSERT INTO carts VALUES (?,?)", (cart, rng.randrange(1, 121)))
        for v in rng.sample(range(1, 301), 3):
            con.execute("INSERT INTO cart_lines VALUES (?,?,?)", (cart, v, rng.randint(1, 2)))
    con.commit()
    con.close()


def oracle_total(con: sqlite3.Connection, cart_id: int) -> int:
    tier, region = con.execute("SELECT c.tier, c.region FROM carts k JOIN customers c ON c.id = k.customer_id WHERE k.id = ?",
                               (cart_id,)).fetchone()
    total = 0
    for v, qty in con.execute("SELECT variant_id, qty FROM cart_lines WHERE cart_id = ?", (cart_id,)).fetchall():
        price, cat, tc = con.execute("SELECT price_cents, category, tax_class FROM variants WHERE id = ?", (v,)).fetchone()
        promo = con.execute("SELECT pct FROM promos WHERE category = ?", (cat,)).fetchone()[0]
        total += line_total(price, qty, promo, TIER_PCT[tier], TAX_BP[(region, tc)])
    return total
