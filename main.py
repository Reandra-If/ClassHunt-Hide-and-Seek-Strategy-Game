from pathlib import Path
import pandas as pd
import random
from models.map_models import Season, make_factory_map, make_hospital_map, make_forest_map

from models.matching_models import Room
from models.skills import (
    SpeedSkill,
    HealSkill,
    FlashlightSkill,
    DashSkill,
    StunSkill,
    InvisibleSkill,
)
from services.matchmaker import Matchmaker
from services.storage import (
    DATA,
    PEMAIN_JSON,
    load_players,
    save_players,
    read_players_summary,
    write_log,
    write_role_log,
    read_log,
    read_history,
    add_history,
)
from data_awal import generate_pemain_json

SKILLS_CSV = DATA / "skills.csv"

SKILL_CLASS_MAP = {
    "SPEED": SpeedSkill,
    "HEAL": HealSkill,
    "FLASHLIGHT": FlashlightSkill,
    "DASH": DashSkill,
    "STUN": StunSkill,
    "INVISIBLE": InvisibleSkill,
}

DEFAULT_SKILLS_DATA = [
    {"kode_skill": "SPEED", "nama_skill": "Speed Boost", "role": "SURVIVOR", "cooldown": 15, "radius": 0, "stun_ticks": 0, "keterangan": "Meningkatkan kecepatan lari survivor sementara"},
    {"kode_skill": "HEAL", "nama_skill": "Heal", "role": "SURVIVOR", "cooldown": 30, "radius": 2, "stun_ticks": 0, "keterangan": "Menyembuhkan HP survivor terdekat yang bebas"},
    {"kode_skill": "FLASHLIGHT", "nama_skill": "Senter (Flashlight)", "role": "SURVIVOR", "cooldown": 25, "radius": 3, "stun_ticks": 2, "keterangan": "Menyenter hunter hingga terkena stun"},
    {"kode_skill": "DASH", "nama_skill": "Dash", "role": "HUNTER", "cooldown": 12, "radius": 0, "stun_ticks": 0, "keterangan": "Meningkatkan kecepatan gerak hunter sementara"},
    {"kode_skill": "STUN", "nama_skill": "Hunter Stun", "role": "HUNTER", "cooldown": 20, "radius": 3, "stun_ticks": 3, "keterangan": "Memberikan efek stun ke survivor dalam radius"},
    {"kode_skill": "INVISIBLE", "nama_skill": "Invisibility", "role": "HUNTER", "cooldown": 30, "radius": 0, "stun_ticks": 0, "keterangan": "Membuat hunter menjadi transparan"},
]


def load_skills_csv() -> pd.DataFrame:
    """Membaca konfigurasi atribut skill dari data/skills.csv (auto-generate jika kosong/belum ada)."""
    DATA.mkdir(parents=True, exist_ok=True)
    if not SKILLS_CSV.exists() or SKILLS_CSV.stat().st_size == 0:
        pd.DataFrame(DEFAULT_SKILLS_DATA).to_csv(SKILLS_CSV, index=False)

    df = pd.read_csv(SKILLS_CSV)
    if df.empty:
        df = pd.DataFrame(DEFAULT_SKILLS_DATA)
        df.to_csv(SKILLS_CSV, index=False)
    return df


def _buat_instance_skill(row: pd.Series):
    """Membuat objek Skill dan menimpa atributnya sesuai baris data di skills.csv."""
    kode = str(row["kode_skill"]).strip().upper()
    skill_cls = SKILL_CLASS_MAP.get(kode)
    if not skill_cls:
        raise ValueError(f"Kode skill '{kode}' di {SKILLS_CSV.name} tidak dikenali.")

    skill_obj = skill_cls()
    skill_obj.name = str(row["nama_skill"]).strip()
    skill_obj.cooldown = int(row["cooldown"])

    if pd.notna(row.get("radius")) and int(row["radius"]) > 0 and hasattr(skill_obj, "RADIUS"):
        skill_obj.RADIUS = int(row["radius"])

    if pd.notna(row.get("stun_ticks")) and int(row["stun_ticks"]) > 0 and hasattr(skill_obj, "STUN_TICKS"):
        skill_obj.STUN_TICKS = int(row["stun_ticks"])

    return skill_obj

def terapkan_skill_ke_match(match, df_skills: pd.DataFrame):
    """Memasang skill beserta atribut dari skills.csv ke Hunter dan seluruh Survivor."""
    hunter_rows = df_skills[df_skills["role"].str.upper() == "HUNTER"]
    survivor_rows = df_skills[df_skills["role"].str.upper() == "SURVIVOR"]

    hunter_skills = [_buat_instance_skill(row) for _, row in hunter_rows.iterrows()]
    if hasattr(match.hunter, "skills"):
        match.hunter.skills = hunter_skills

    for survivor in match.survivors:
        surv_skills = [_buat_instance_skill(row) for _, row in survivor_rows.iterrows()]
        if hasattr(survivor, "skills"):
            survivor.skills = surv_skills


def main():
    if not PEMAIN_JSON.exists():
        generate_pemain_json()

    df_skills = load_skills_csv()
    print("Simulasi Game Hide and Seek")
    print("\nATRIBUT SKILL AKTIF (dari skills.csv):")
    print(df_skills[["kode_skill", "nama_skill", "role", "cooldown", "radius", "stun_ticks"]].to_string(index=False))
    print()

    host, calon_anggota = load_players()

    room = Room(host=host)
    sisa_solo = []

    for p in calon_anggota:
        success = room.add_member(p)
        if success:
            print(f"-> {p.nickname} ({p.rank_system}) berhasil bergabung ke Room.")
        else:
            alasan = "Room sudah penuh" if len(room.members) >= Room.MAX_SLOTS else "Selisih rank terlalu jauh"
            print(f"-> {p.nickname} gagal bergabung ({alasan}!).")
            sisa_solo.append(p)

    matchmaker = Matchmaker()
    matchmaker.start_matching(room)
    for p in sisa_solo:
        matchmaker.start_matching(Room(host=p))

    match = matchmaker.process_queue(verbose=True)
    if match:
        terapkan_skill_ke_match(match, df_skills)

        print("\nMEMULAI PERTANDINGAN")
        winner = match.run()
        print(f"\nHASIL AKHIR: Pemenang Match adalah {winner}!")

        print("\nUPDATE RANK & ROLE PLAYERS:")
        for p in matchmaker.last_matched_players:
            adalah_hunter = (p.nickname == match.hunter.name)
            menang = (winner == "HUNTER") if adalah_hunter else (winner == "SURVIVOR")
            if menang:
                p.rank_system.add_win()
            else:
                p.rank_system.add_loss()
            p.record_role("H" if adalah_hunter else "S")
            peran = "Hunter" if adalah_hunter else "Survivor"
            print(f"{p.nickname} ({peran}): New Rank -> {p.rank_system} | Hunter 10 match: {p.hunter_count()}/3")

        save_players(host, calon_anggota)
        write_log(match.logs)
        write_role_log(matchmaker.last_role_logs)
        add_history(match)

        print("\nRingkasan Pemain (JSON):", read_players_summary())
        print("\nRiwayat match terakhir (CSV):\n", read_history().tail(3).to_string(index=False))
        print("\nLog terakhir (TXT):", *read_log(3), sep="\n")


if __name__ == "__main__":
    main()