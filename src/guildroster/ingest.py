"""Intake for one semicolon separated line per Guild roster event.

A line is taken whole or refused under the first rule it breaks, mirroring the
independent reference reader used by the counted checks.  The accepted fields
are exactly the documented grammar:

    ``at;guild;contrib;rank;note``

* ``at``      — exactly ten digits inside ``[AT_MIN, AT_MAX]``;
* ``guild``   — ``[a-z][a-z0-9._-]{2,31}``;
* ``contrib`` — one to six digits starting with a non-zero digit, in
                ``[NUM_MIN, NUM_MAX]``;
* ``rank``    — one of :data:`guildroster.PHASES`;
* ``note``    — whitespace-normalised, non-empty and at most ``NOTE_MAX``.

A refused line never reaches the record list and is counted once under the
short code of the rule it broke.  Ids are assigned in acceptance order
starting at zero, so the id of a record is also its position in the returned
list.
"""

from __future__ import annotations

from . import (
    AT_MAX,
    AT_MIN,
    AT_RE,
    ENTITY_RE,
    NOTE_MAX,
    NUM_MAX,
    NUM_MIN,
    NUM_RE,
    PHASES,
    Meter,
)

DELIM = ";"
FIELDS = 5

#: Stable reason codes; every rejection increments exactly one of them.
REASON_FIELDS = "bad_fields"
REASON_AT = "bad_at"
REASON_GUILD = "bad_guild"
REASON_CONTRIB = "bad_contrib"
REASON_RANK = "bad_rank"
REASON_NOTE = "bad_note"

_RANK_NAMES = frozenset(PHASES)


def _normalize_note(text):
    """Collapse every whitespace run to one space and trim the ends."""
    return " ".join(text.split())


def parse_line(line):
    """Validate one raw line.

    Returns ``(record, reason)``; exactly one of the two is ``None``.
    """
    if not isinstance(line, str):
        return None, REASON_FIELDS
    parts = line.strip().split(DELIM)
    if len(parts) != FIELDS:
        return None, REASON_FIELDS

    at_text, entity, num_text, rank, note_raw = parts

    if not AT_RE.fullmatch(at_text):
        return None, REASON_AT
    at = int(at_text)
    if not AT_MIN <= at <= AT_MAX:
        return None, REASON_AT

    if not ENTITY_RE.fullmatch(entity):
        return None, REASON_GUILD

    if not NUM_RE.fullmatch(num_text):
        return None, REASON_CONTRIB
    contrib = int(num_text)
    if not NUM_MIN <= contrib <= NUM_MAX:
        return None, REASON_CONTRIB

    if rank not in _RANK_NAMES:
        return None, REASON_RANK

    note = _normalize_note(note_raw)
    if not note or len(note) > NOTE_MAX:
        return None, REASON_NOTE

    return (
        {
            "at": at,
            "guild": entity,
            "contrib": contrib,
            "rank": rank,
            "note": note,
        },
        None,
    )


def parse_lines(lines, meter=None):
    """Split and validate raw lines into records.

    Returns ``(records, reasons)``.  ``reasons`` maps a short code to the
    number of lines dropped for it; the values sum to the rejected count.
    """
    meter = meter if meter is not None else Meter()
    records = []
    reasons = {}
    for line in lines:
        meter.charge(1)
        record, reason = parse_line(line)
        if record is None:
            reasons[reason] = reasons.get(reason, 0) + 1
            continue
        record["id"] = len(records)
        records.append(record)
    return records, reasons
