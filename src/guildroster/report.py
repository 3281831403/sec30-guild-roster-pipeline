"""Run summary and rendered footer.

The summary has exactly the eleven contracted keys and nothing else: intake
totals with the per-reason refusal split, the record count, the resident
cache keys, the request/hit tallies, the cache hit/miss counters, the largest
contribution seen and the schema version.  There is deliberately no wall
clock or millisecond field, so two passes over one batch render byte for byte
identical text.
"""

from __future__ import annotations

import json

from . import VERSION


def build(state):
    """Collect the counters for a run."""
    stats = state["stats"]
    cache = state["cache"]
    records = state["records"]
    return {
        "accepted": int(stats.get("accepted", 0)),
        "rejected": int(stats.get("rejected", 0)),
        "reject_reasons": dict(sorted(stats.get("reject_reasons", {}).items())),
        "records": len(records),
        "keys": cache.keys(),
        "requests": int(stats.get("requests", 0)),
        "hits": int(stats.get("hits", 0)),
        "cache_hits": int(cache.hits),
        "cache_misses": int(cache.misses),
        "largest_contrib": max(
            (int(record["contrib"]) for record in records), default=0
        ),
        "version": VERSION,
    }


def render(report):
    """Render a summary as deterministic JSON text."""
    return json.dumps(report, indent=1, sort_keys=True)
