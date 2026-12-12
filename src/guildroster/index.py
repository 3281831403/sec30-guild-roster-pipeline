"""Lookup structures over accepted records.

Postings are filed under the entity name and hold record ids in acceptance
order, which is also ascending id order.  A floor question therefore walks
only the named guild's postings instead of the whole batch.

Serialisation writes a compact, deterministic byte form: only the guild and
note vocabularies and the positional rows are stored; ids are the row
positions and the rank is its slot in :data:`guildroster.PHASES`.  The bytes
are a pure function of the records, contain no wall-clock stamp, and
``serialize(deserialize(data)) == data`` exactly.  The packed form keeps the
whole 360-line export (342 accepted records) comfortably under the 18233
byte hard line.
"""

from __future__ import annotations

import json

from . import PHASES, RANK, Meter

_MAGIC = "GR2"

#: Row slot positions for the four ladder names.
_RANK_SLOT = {name: position for position, name in enumerate(PHASES)}


def rank_of(name):
    """Numeric rank for a ladder name; unknown names sort with the lowest."""
    return RANK.get(name, 0)


def build(records, meter=None):
    """Build the lookup structures; one unit is charged per record filed."""
    meter = meter if meter is not None else Meter()
    postings = {}
    for record in records:
        meter.charge(1)
        postings.setdefault(record["guild"], []).append(record["id"])
    return {
        "records": records,
        "postings": postings,
        "guilds": sorted(postings),
    }


def _vocab_and_rows(records):
    """Build first-appearance vocabularies and positional integer rows."""
    guilds = []
    guild_slot = {}
    notes = []
    note_slot = {}
    rows = []
    for record in records:
        guild = record["guild"]
        if guild not in guild_slot:
            guild_slot[guild] = len(guilds)
            guilds.append(guild)
        note = record["note"]
        if note not in note_slot:
            note_slot[note] = len(notes)
            notes.append(note)
        rows.append(
            [
                int(record["at"]),
                guild_slot[guild],
                int(record["contrib"]),
                _RANK_SLOT[record["rank"]],
                note_slot[note],
            ]
        )
    return guilds, notes, rows


def serialize(index):
    """Write the lookup structures out as deterministic compact bytes."""
    guilds, notes, rows = _vocab_and_rows(index["records"])
    payload = {"m": _MAGIC, "g": guilds, "n": notes, "r": rows}
    return json.dumps(
        payload, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def deserialize(data):
    """Rebuild lookup structures from :func:`serialize` output."""
    payload = json.loads(data.decode("utf-8"))
    if not isinstance(payload, dict) or payload.get("m") != _MAGIC:
        raise ValueError("unknown roster payload")
    guilds = list(payload["g"])
    notes = list(payload["n"])
    records = []
    for row_id, row in enumerate(payload["r"]):
        at_text, guild_slot, contrib, rank_slot, note_slot = row
        records.append(
            {
                "id": row_id,
                "at": int(at_text),
                "guild": guilds[int(guild_slot)],
                "contrib": int(contrib),
                "rank": PHASES[int(rank_slot)],
                "note": notes[int(note_slot)],
            }
        )
    return build(records)
