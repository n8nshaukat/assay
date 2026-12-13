"""Reference pricing contract for the Nibble N Pop suite (synthetic menu, SGD).

quote({"item": id, "qty": n}) -> {"unit": float, "total": float} or {"error": str}
Three patterns: fixed (per piece), tiered by pax (unit price drops at thresholds),
fixed-price bundles (one price per box, qty = number of boxes).
"""
MENU = {
    "mini-tart":   {"pattern": "fixed", "price": 1.80, "min_qty": 12},
    "door-gift":   {"pattern": "tiered", "tiers": [(1, 3.50), (50, 3.00), (100, 2.60)], "min_qty": 30},
    "dessert-box": {"pattern": "bundle", "price": 48.00, "min_qty": 1},
}


def quote(inp):
    item, qty = inp.get("item"), inp.get("qty")
    m = MENU.get(item)
    if m is None:
        return {"error": "unknown item"}
    if not isinstance(qty, int) or qty < m["min_qty"]:
        return {"error": f"minimum {m['min_qty']}"}
    if m["pattern"] == "tiered":
        unit = [p for q, p in m["tiers"] if qty >= q][-1]
    else:
        unit = m["price"]
    return {"unit": unit, "total": round(unit * qty, 2)}
