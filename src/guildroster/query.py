"""Condition screening and hit assembly.

A condition carries exactly four keys -- ``guild``, ``min_rank``, ``since``
and ``limit`` -- and the screen is strict: a malformed condition is refused
whole before it can touch the cache, the counters or the meter.

A valid condition is answered from the named guild's posting list.  Every
candidate must satisfy the rank floor and the starting timestamp; survivors
are ordered newest first with the acceptance id as the tie breaker and only
then is the requested limit applied.  This is the same ordering the
independent reference reader uses, so the returned id sequence is identical
position by position.
"""

from __future__ import annotations

from . import (
    ENTITY_KEY,
    ENTITY_RE,
    FLOOR_KEY,
    LIMIT_MAX,
    POSITIONAL,
    RANK,
    SPEC_KEYS,
    Meter,
)

REASON_SPEC = "bad_spec"
REASON_KEYS = "bad_keys"
REASON_GUILD = "bad_guild"
REASON_RANK = "bad_rank"
REASON_SINCE = "bad_since"
REASON_LIMIT = "bad_limit"


def validate(spec):
    """Return ``(ok, reason)`` for a condition."""
    if not isinstance(spec, dict):
        return False, REASON_SPEC
    if set(spec.keys()) != SPEC_KEYS:
        return False, REASON_KEYS

    entity = spec[ENTITY_KEY]
    if not isinstance(entity, str) or not ENTITY_RE.fullmatch(entity):
        return False, REASON_GUILD

    floor = spec[FLOOR_KEY]
    if not isinstance(floor, str) or floor not in RANK:
        return False, REASON_RANK

    since = spec["since"]
    if isinstance(since, bool) or not isinstance(since, int):
        return False, REASON_SINCE

    limit = spec["limit"]
    if (
        isinstance(limit, bool)
        or not isinstance(limit, int)
        or not 1 <= limit <= LIMIT_MAX
    ):
        return False, REASON_LIMIT

    return True, ""


def _hit(record):
    """Project one record onto the frozen five-field Hit shape."""
    return {name: record[name] for name in POSITIONAL}


def run(index, cache, spec, meter=None):
    """Assemble the hits for an already validated condition.

    The meter charges one unit per posting id examined.  A memoised answer
    costs no scan units; the store hands back copies, and the hits built on a
    miss are fresh dictionaries, so callers can mutate the returned list
    freely.
    """
    meter = meter if meter is not None else Meter()
    entity = spec[ENTITY_KEY]
    floor_rank = RANK[spec[FLOOR_KEY]]
    since = spec["since"]
    limit = spec["limit"]
    key = (entity, floor_rank, since, limit)

    cached = cache.get(key)
    if cached is not None:
        return cached

    records = index["records"]
    chosen = []
    for identifier in index["postings"].get(entity, ()):
        meter.charge(1)
        record = records[identifier]
        if RANK[record["rank"]] >= floor_rank and record["at"] >= since:
            chosen.append(record)

    chosen.sort(key=lambda record: (-record["at"], record["id"]))
    hits = [_hit(record) for record in chosen[:limit]]
    cache.put(key, hits)
    return hits
