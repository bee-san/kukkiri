"""Card order: prerequisites first, twins kept apart, then levels.

Without the Kukkiri Gate add-on, Anki shows new cards in this order (deck option
"New card gather order: Ascending position"), so the order is the whole curriculum.
"""

from __future__ import annotations

from dataclasses import dataclass

from .content import Content

LEVEL_SIZE = 25
# Two twins never come within this many grammar points of each other, when it can be helped.
TWIN_GAP = 4
# A contrast set's card comes this many grammar points after its last member, so that member
# has had a few days alone first.
SET_DELAY = 6
# A point's Build card comes this many grammar points after its Catch, so you have caught it for
# several days before you produce it. With Kukkiri Gate it waits for a 21-day Catch instead.
BUILD_DELAY = 10


@dataclass
class Plan:
    order: list[str]                 # point ids in teaching order
    position: dict[str, int]         # point id -> 1-based position
    level: dict[str, int]            # point id -> level
    set_position: dict[str, float]   # set id -> position between points (x.5 sorts after point x;
                                     # past the last point, sets follow one per slot)


class CurriculumError(Exception):
    pass


def plan(content: Content) -> Plan:
    points = {p.id: p for p in content.points}
    file_rank = {p.id: i for i, p in enumerate(content.points)}
    twins: dict[str, set[str]] = {pid: set() for pid in points}
    for p in content.points:
        for t in p.twins:
            if t in points:
                twins[p.id].add(t)
                twins[t].add(p.id)
    for s in content.sets:
        for m in s.members:
            twins.setdefault(m, set()).update(x for x in s.members if x != m)

    rank = {pid: i for i, pid in enumerate(content.order)}
    placed: list[str] = []
    remaining = set(points)
    while remaining:
        ready = [pid for pid in remaining if all(r in placed for r in points[pid].requires)]
        if not ready:
            raise CurriculumError(f"prerequisites form a cycle among: {sorted(remaining)}")
        ready.sort(key=lambda pid: (rank.get(pid, len(rank)), points[pid].stage, file_rank[pid]))
        recent = set(placed[-TWIN_GAP:])
        if rank:
            # An explicit order is kept, except that a twin may wait a few places.
            window = ready[:TWIN_GAP]
        else:
            window = [pid for pid in ready if points[pid].stage == points[ready[0]].stage]
        choice = next((pid for pid in window if not (twins.get(pid, set()) & recent)), ready[0])
        placed.append(choice)
        remaining.discard(choice)

    position = {pid: i + 1 for i, pid in enumerate(placed)}
    level = {pid: (i // LEVEL_SIZE) + 1 for i, pid in enumerate(placed)}
    # Each set wants a slot SET_DELAY points after its last member. Sets never share a slot, and
    # sets whose last member comes near the end run on past it, one a day, instead of piling up
    # on the final day.
    wanted = sorted(
        ((max(position[m] for m in s.members if m in position) + SET_DELAY, s.id) for s in content.sets),
    )
    set_position = {}
    taken = 0
    for want, sid in wanted:
        slot = max(want, taken + 1)
        set_position[sid] = slot + 0.5
        taken = slot
    return Plan(placed, position, level, set_position)
