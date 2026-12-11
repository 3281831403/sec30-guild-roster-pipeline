"""Guild roster ledger pipeline.

Stages exchange plain dicts, and the shapes below are the contract; they do not
move between versions:

    Record = {"id": int, "at": int, "guild": str, "contrib": int, "rank": str, "note": str}
    Hit    = {"id": int, "at": int, "guild": str, "contrib": int, "rank": str}
    Spec   = {"guild": str, "min_rank": str, "since": int, "limit": int}

Ranks run from recruit through leader; a floor names one of them. A condition limit stops at 50.

Work is counted in abstract units: a stage charges for every item it examines.
A caller may hand in a meter; otherwise the stage charges a throw-away one, so
nothing depends on module level state and a replay costs the same every time.
"""

__all__ = ["Meter", "__version__"]

__version__ = "roster-2"
VERSION = "roster-2"

PHASES = ("recruit", "member", "officer", "leader")
RANK = {name: position for position, name in enumerate(PHASES)}
PHASE_KEY = "rank"
ENTITY_KEY = "guild"
FLOOR_KEY = "min_rank"
LIMIT_MAX = 50
POSITIONAL = ("id", "at", "guild", "contrib", "rank")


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
