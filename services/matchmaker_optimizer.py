from __future__ import annotations

import random
from typing import Any, Callable


def saring_kandidat_matchmaker(
    antrean: list[Any],
    must_include: Any,
    ambil_tiers: Callable[[Any], list[int]],
    ambil_jumlah_pemain: Callable[[Any], int],
    adalah_solo_bot: Callable[[Any], bool],
    maks_solo_per_tier: int = 6,
    rng: random.Random | None = None,
) -> list[Any]:
    """Pangkas kandidat bot solo sebelum backtracking agar tetap cepat pada 250+ akun."""
    if must_include is None:
        return list(antrean)

    tier_target = ambil_tiers(must_include)
    if not tier_target:
        return [must_include]

    t_min, t_max = min(tier_target), max(tier_target)
    if t_max - t_min > 1:
        return [must_include]

    if t_max == t_min:
        tier_valid = {t for t in (t_min - 1, t_min, t_min + 1) if 0 <= t <= 4}
    else:
        tier_valid = {t_min, t_max}

    room_prioritas: list[Any] = []
    solo_per_tier: dict[int, list[Any]] = {t: [] for t in tier_valid}

    for room in antrean:
        if room is must_include:
            continue
        tiers = ambil_tiers(room)
        if not tiers or any(t not in tier_valid for t in tiers):
            continue
        if adalah_solo_bot(room) and ambil_jumlah_pemain(room) == 1:
            solo_per_tier[tiers[0]].append(room)
        else:
            room_prioritas.append(room)

    urutan_tier = sorted(
        tier_valid,
        key=lambda t: (0 if t_min <= t <= t_max else 1, abs(t - t_min)),
    )

    solo_terpilih: list[Any] = []
    for t in urutan_tier:
        kandidat = list(solo_per_tier[t])
        if rng is not None:
            rng.shuffle(kandidat)
        solo_terpilih.extend(kandidat[:maks_solo_per_tier])

    return [must_include] + room_prioritas + solo_terpilih