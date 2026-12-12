"""End to end wiring.

``build`` turns a batch of raw lines into the state every later call works
against; ``search`` answers one condition; ``summarize`` and ``text`` expose
the run summary.

Two ledgers are kept apart by contract: the meter handed into ``build``
(or the throw-away build meter) counts intake and index work, while
``state["meter"]`` is a fresh ledger that counts only rank-lookup work.  No
query unit is ever charged to the entry ledger and vice versa.

The intake is fed one line at a time so a very large batch never has to be
materialised twice, which keeps peak memory flat when the collector replays a
busy hour.
"""

from __future__ import annotations

from . import Meter
from . import cache as cache_mod
from . import index as index_mod
from . import ingest as ingest_mod
from . import query as query_mod
from . import report as report_mod

DEFAULT_CAPACITY = 8


def build(lines, capacity=DEFAULT_CAPACITY, meter=None):
    """Build the state for a batch of raw lines."""
    entry_meter = meter if meter is not None else Meter()
    records, reasons = ingest_mod.parse_lines(lines, meter=entry_meter)
    index_obj = index_mod.build(records, meter=entry_meter)
    accepted = len(records)
    rejected = sum(reasons.values())
    return {
        "capacity": int(capacity),
        "records": records,
        "index": index_obj,
        "cache": cache_mod.Cache(int(capacity)),
        # Dedicated query ledger: never shared with the entry ledger.
        "meter": Meter(),
        "stats": {
            "accepted": accepted,
            "rejected": rejected,
            "reject_reasons": reasons,
            "requests": 0,
            "hits": 0,
        },
    }


def search(state, spec):
    """Answer one condition.

    Returns ``{"ok": True, "reason": "", "hits": [...]}`` for a valid
    condition and ``{"ok": False, "reason": code, "hits": []}`` for a
    malformed one.  A refused condition moves no counter, warms no cache and
    charges no query unit.
    """
    ok, reason = query_mod.validate(spec)
    if not ok:
        return {"ok": False, "reason": reason, "hits": []}
    stats = state["stats"]
    stats["requests"] += 1
    hits = query_mod.run(
        state["index"], state["cache"], spec, meter=state["meter"]
    )
    stats["hits"] += len(hits)
    return {"ok": True, "reason": "", "hits": hits}


def summarize(state):
    """Return the run summary for a state."""
    return report_mod.build(state)


def text(state):
    """Return the rendered run summary for a state."""
    return report_mod.render(report_mod.build(state))
