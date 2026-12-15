"""Properties for the Nibble N Pop pricing contract: rules that must hold for ANY order,
not just the nine hand-picked cases. Kept independent of pricing_ref.py on purpose:
these encode the business rules, so they can check the real site's pricing later.
"""
KNOWN = {"mini-tart", "door-gift", "dessert-box"}


def _ok(out):
    return isinstance(out, dict) and "error" not in out


def result_shape(inp, out):
    """Every answer is either a quote {unit, total} or a refusal {error}, never both or neither."""
    if not isinstance(out, dict):
        return f"not a dict: {out!r}"
    if "error" in out:
        return set(out) == {"error"} or f"refusal carries extra fields {sorted(out)}"
    return set(out) == {"unit", "total"} or f"quote fields {sorted(out)}"


def total_is_unit_times_qty(inp, out):
    if _ok(out):
        return abs(out["total"] - round(out["unit"] * inp["qty"], 2)) < 1e-9 or "total != unit x qty (to the cent)"


def total_never_negative(inp, out):
    if _ok(out):
        return out["total"] > 0 and out["unit"] > 0 or "zero or negative price"


def accepted_stays_accepted(inp, out, call):
    """Minimums only: if qty is accepted, qty + 1 must be too (no hidden maximum)."""
    if _ok(out):
        nxt = call({**inp, "qty": inp["qty"] + 1})
        return _ok(nxt) or f"qty {inp['qty']} accepted but {inp['qty'] + 1} refused: {nxt}"


def unit_price_never_rises(inp, out, call):
    """Ordering more never raises the per-piece price."""
    if _ok(out):
        nxt = call({**inp, "qty": inp["qty"] + 1})
        return nxt["unit"] <= out["unit"] or f"unit {out['unit']} -> {nxt['unit']} at qty {inp['qty'] + 1}"


def fewer_never_costs_more(inp, out, call):
    """A customer should never pay more in total for a smaller order (no price cliff at a tier).
    Compares qty with qty + extra (generated), so a cliff a few pieces below a tier is reachable."""
    if _ok(out):
        bigger = inp["qty"] + inp["extra"]
        nxt = call({"item": inp["item"], "qty": bigger})
        return nxt["total"] >= out["total"] or (
            f"{inp['qty']} pcs cost {out['total']} but {bigger} pcs cost {nxt['total']}")


def junk_is_refused(inp, out):
    """Unknown items and non-whole quantities are refused politely, never priced."""
    qty = inp.get("qty")
    bad = inp.get("item") not in KNOWN or not isinstance(qty, int) or isinstance(qty, bool)  # JSON true is not 1
    if bad:
        return not _ok(out) or f"junk input was priced: {out}"
