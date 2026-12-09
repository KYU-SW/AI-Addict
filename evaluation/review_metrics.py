"""Statistics and interval matching for the blinded demo review."""

import math

from evaluation.common import Episode


def matches(left: Episode, right: Episode, end: float) -> bool:
    left_end = end if left.end is None else left.end
    right_end = end if right.end is None else right.end
    return (left.room_id == right.room_id and left.parameter == right.parameter
            and max(left.start, right.start) < min(left_end, right_end))


def wilson(successes: int, total: int) -> list[float] | None:
    if not total:
        return None
    z = 1.959963984540054
    p = successes / total
    denominator = 1 + z**2 / total
    center = (p + z**2 / (2 * total)) / denominator
    margin = z * math.sqrt(p * (1 - p) / total + z**2 / (4 * total**2)) / denominator
    return [max(0.0, center - margin), min(1.0, center + margin)]


LABELS = ("real", "artifact", "uncertain")


def kappa(rows: list[list[str]]) -> float | None:
    if not rows:
        return None
    n = len(rows)
    readers = len(rows[0])
    observed = sum(sum(row.count(c) * (row.count(c) - 1) for c in LABELS)
                   for row in rows) / (n * readers * (readers - 1))
    if readers == 2:
        expected = sum(sum(row[0] == c for row in rows) * sum(row[1] == c for row in rows)
                       for c in LABELS) / n**2
    else:
        expected = sum((sum(row.count(c) for row in rows) / (n * readers))**2 for c in LABELS)
    return (observed - expected) / (1 - expected) if expected < 1 else None
