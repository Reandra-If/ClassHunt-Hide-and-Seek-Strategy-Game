import random
import sys
from models.enums import RankTier
from models.map_models import make_factory_map
from services.game_match import Match
from services.storage import (
    PEMAIN_JSON,
    add_history,
    init_players_json,
    load_players,
    read_history,
)

MIN_DATA = 10
DAFTAR_NAMA_AWAL = [
    "Putri", "Bob", "Charlie", "Diana", "Eve", "Frank",
    "Reandra", "Nabil", "Gina", "Hana", "Ivan", "Joko",
]


def generate_pemain_json(force_reset: bool = False):
    """Membangkitkan minimal 10 data pemain ke data/pemain.json secara otomatis (bukan ketik manual)."""
    if PEMAIN_JSON.exists() and not force_reset:
        host, lainnya = load_players()
        if (1 + len(lainnya)) >= MIN_DATA:
            print(f"pemain.json sudah berisi {1 + len(lainnya)} data pemain, tidak diisi ulang.")
            return

    rng = random.Random(42)
    tiers = [RankTier.BRONZE, RankTier.SILVER, RankTier.GOLD, RankTier.PLATINUM]

    records = []
    for idx, nama in enumerate(DAFTAR_NAMA_AWAL):
        tier = RankTier.GOLD if idx == 0 else rng.choices(tiers, weights=[2, 4, 4, 2], k=1)[0]
        records.append({
            "nickname": nama,
            "tier": tier.name,
            "stars": rng.randint(1, 9),
        })

    payload = {
        "host": records[0],
        "pemain": records[1:],
    }
    init_players_json(payload, overwrite=True)
    print(f"Selesai: {len(records)} data pemain di-generate ke {PEMAIN_JSON.name}.")


def main():
    force_reset = "--reset" in sys.argv

    # 1. Generate data JSON (Bagian kamu - minimal 10 data, tanpa ketik manual)
    generate_pemain_json(force_reset=force_reset)

    # 2. Generate data CSV (Bagian teman - dibiarkan tetap berjalan)
    if len(read_history()) >= MIN_DATA:
        print("riwayat_match.csv sudah berisi data, tidak diisi ulang.")
        return

    host, lainnya = load_players()
    semua_nama = [host.nickname] + [p.nickname for p in lainnya]

    for seed in range(1, MIN_DATA + 1):
        rng = random.Random(seed)
        nama = rng.sample(semua_nama, 6)
        m = Match(nama, make_factory_map(), seed=seed, verbose=False)
        m.run()
        add_history(m)
    print(f"Selesai: {len(read_history())} baris di riwayat_match.csv")


if __name__ == "__main__":
    main()