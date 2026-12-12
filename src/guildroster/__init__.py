"""Guild roster ledger pipeline.

Stages exchange plain dicts, and the shapes below are the contract; they do not
move between versions:

    Record = {"id": int, "at": int, "guild": str, "contrib": int,
              "rank": str, "note": str}
    Hit    = {"id": int, "at": int, "guild": str, "contrib": int, "rank": str}
    Spec   = {"guild": str, "min_rank": str, "since": int, "limit": int}

Ranks run from recruit through leader; a floor names one of them. A condition
carries exactly those four keys and its limit stops at 50.

Work is counted in abstract units: a stage charges for every item it examines.
The intake/build ledger handed to :func:`guildroster.pipeline.build` and the
per-state query ledger are kept strictly separate, so bookkeeping for the
roster entry and for the rank lookups can never be moved onto the other
column. A caller may hand in a meter; otherwise the stage charges a
throw-away one, so nothing depends on module level state and a replay costs
the same every time.
"""

from __future__ import annotations

import re

__all__ = ["Meter", "VERSION", "__version__", "PHASES", "RANK",
           "ENTITY_KEY", "FLOOR_KEY", "PHASE_KEY", "LIMIT_MAX",
           "AT_MIN", "AT_MAX", "NUM_MIN", "NUM_MAX", "NOTE_MAX",
           "ENTITY_RE", "AT_RE", "NUM_RE", "POSITIONAL"]

__version__ = "roster-2"
VERSION = "roster-2"

PHASES = ("recruit", "member", "officer", "leader")
RANK = {name: position for position, name in enumerate(PHASES)}
PHASE_KEY = "rank"
ENTITY_KEY = "guild"
FLOOR_KEY = "min_rank"
LIMIT_MAX = 50

#: The documented timestamp window and numeric/contribution window.
AT_MIN = 1600000000
AT_MAX = 1900000000
NUM_MIN = 1
NUM_MAX = 999999
NOTE_MAX = 160

#: Grammars shared by intake and condition screening.
ENTITY_RE = re.compile(r"[a-z][a-z0-9._-]{2,31}\Z")
AT_RE = re.compile(r"[0-9]{10}\Z")
NUM_RE = re.compile(r"[1-9][0-9]{0,5}\Z")

POSITIONAL = ("id", "at", "guild", "contrib", "rank")

SPEC_KEYS = frozenset((ENTITY_KEY, FLOOR_KEY, "since", "limit"))


class Meter:
    """Accumulates abstract work units."""

    __slots__ = ("ops",)

    def __init__(self):
        self.ops = 0

    def charge(self, units=1):
        units = int(units)
        if units > 0:
            self.ops += units

    def reset(self):
        self.ops = 0

    def __repr__(self):  # pragma: no cover - debugging aid
        return "Meter(ops=%d)" % self.ops
