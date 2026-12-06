import contextlib
import io
import random
import sys
from models.enums import RankTier, State
from models.map_models import make_factory_map
from services.game_match import Match
from services.storage import (
    PEMAIN_JSON,
    RIWAYAT_CSV,
    SKILL_TXT,
    init_players_json,
    load_players,
    read_history,
    read_skill_log,
    save_bulk_history,
    write_skill_log,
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
            print(f"{PEMAIN_JSON.name} sudah berisi {1 + len(lainnya)} data pemain, tidak diisi ulang.")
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


def generate_csv_dan_txt_awal(force_reset: bool = False):
    """Membangkitkan minimal 10 data riwayat match (CSV) dan log penggunaan skill (TXT) secara otomatis."""
    csv_sudah_cukup = RIWAYAT_CSV.exists() and len(read_history()) >= MIN_DATA
    txt_sudah_cukup = SKILL_TXT.exists() and len(read_skill_log(0)) >= MIN_DATA

    if not force_reset and csv_sudah_cukup and txt_sudah_cukup:
        print(f"{RIWAYAT_CSV.name} dan {SKILL_TXT.name} sudah berisi data, tidak diisi ulang.")
        return

    host, lainnya = load_players()
    semua_nama = [host.nickname] + [p.nickname for p in lainnya]

    daftar_riwayat = []
    semua_log_skill = []

    for seed in range(1, MIN_DATA + 1):
        rng = random.Random(seed)
        nama = rng.sample(semua_nama, 6)
        # verbose=True agar m.logs terisi, redirect_stdout menahan cetakan ke layar
        with contextlib.redirect_stdout(io.StringIO()):
            m = Match(nama, make_factory_map(), seed=seed, verbose=True)
            m.run()

        daftar_riwayat.append({
            "match_id": seed,
            "map": m.map.name,
            "hunter": m.hunter.name,
            "pemenang": m.winner,
            "durasi_detik": m.time,
            "survivor_kabur": sum(s.state == State.ESCAPED for s in m.survivors),
            "session_id": 0,
            "map_index": 0,
        })
        semua_log_skill.extend(line for line in m.logs if "[SKILL]" in line)

    if force_reset or not csv_sudah_cukup:
        save_bulk_history(daftar_riwayat, overwrite=True)
        print(f"Selesai: {len(read_history())} baris riwayat match di-generate ke {RIWAYAT_CSV.name}.")

    if force_reset or not txt_sudah_cukup:
        jumlah = write_skill_log(
            semua_log_skill,
            header="=== GENERATE AWAL LOG PENGGUNAAN SKILL (10 MATCH) ===",
            overwrite=True,
        )
        print(f"Selesai: {jumlah} baris log penggunaan skill di-generate ke {SKILL_TXT.name}.")


def main():
    force_reset = "--reset" in sys.argv
    generate_pemain_json(force_reset=force_reset)
    generate_csv_dan_txt_awal(force_reset=force_reset)


if __name__ == "__main__":
    main()
