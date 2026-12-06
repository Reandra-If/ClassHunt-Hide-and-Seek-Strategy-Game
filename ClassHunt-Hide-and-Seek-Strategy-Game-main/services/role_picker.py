import random
from models.matching_models import HUNTER_WINDOW, MAX_HUNTER, RoomPlayer


def pick_hunter(players: list, rng: random.Random = None) -> tuple[RoomPlayer, list[str]]:
    if not players:
        raise ValueError("Daftar pemain untuk undian hunter tidak boleh kosong.")

    if rng is None:
        rng = random.Random()

    logs = []
    eligible = []

    for player in players:
        count = player.hunter_count()
        if count >= MAX_HUNTER:
            logs.append(
                f"[ROLE] {player.nickname} dilewati dari undian hunter ({count}/{HUNTER_WINDOW})"
            )
        else:
            eligible.append(player)

    if eligible:
        hunter = rng.choice(eligible)
        kandidat_str = ", ".join(p.nickname for p in eligible)
        logs.append(
            f"[ROLE] Undian hunter dari {len(eligible)} kandidat [{kandidat_str}]: "
            f"{hunter.nickname} terpilih sebagai Hunter ({hunter.hunter_count()}/{HUNTER_WINDOW})."
        )
        return hunter, logs

    min_count = min(p.hunter_count() for p in players)
    lowest_players = [p for p in players if p.hunter_count() == min_count]
    hunter = rng.choice(lowest_players)
    logs.append(
        f"[ROLE] Semua pemain mencapai batas hunter ({MAX_HUNTER}/{HUNTER_WINDOW}). "
        f"Fallback: {hunter.nickname} dipilih karena hunter paling sedikit ({min_count}/{HUNTER_WINDOW})."
    )
    return hunter, logs