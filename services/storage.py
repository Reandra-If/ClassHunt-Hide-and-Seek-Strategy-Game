import json
from pathlib import Path
import pandas as pd
from models.enums import RankTier, State
from models.matching_models import RankSystem, RoomPlayer

DATA = Path(__file__).resolve().parent.parent / "data"
PEMAIN_JSON = DATA / "pemain.json"
LOG_TXT = DATA / "log_match.txt"
RIWAYAT_CSV = DATA / "riwayat_match.csv"
KOLOM = ["match_id", "map", "hunter", "pemenang", "durasi_detik", "survivor_kabur"]


def _ensure_data_dir():
    DATA.mkdir(parents=True, exist_ok=True)


def _to_player(d: dict) -> RoomPlayer:
    if not isinstance(d, dict):
        raise TypeError("Setiap entri pemain harus berupa dictionary.")
    for field in ("nickname", "tier", "stars"):
        if field not in d:
            raise KeyError(f"Field '{field}' tidak ditemukan pada data pemain.")
    tier_name = str(d["tier"]).upper()
    if tier_name not in RankTier.__members__:
        raise ValueError(f"Tier rank '{d['tier']}' tidak valid.")
    stars = int(d["stars"])
    if stars < 0:
        raise ValueError(f"Jumlah bintang tidak boleh negatif ({stars}).")
    return RoomPlayer(d["nickname"], RankSystem(RankTier[tier_name], stars))


def _to_dict(p: RoomPlayer) -> dict:
    return {
        "nickname": p.nickname,
        "tier": p.rank_system.tier.name,
        "stars": p.rank_system.stars,
    }


# ==============================================================================
# BAGIAN JSON: DATA PEMAIN (TUGAS KAMU)
# ==============================================================================

def init_players_json(payload: dict, overwrite: bool = False) -> bool:
    """Membuat file pemain.json dari dictionary hasil generate (bukan ketik manual)."""
    _ensure_data_dir()
    # Validasi serialisasi & deserialisasi string JSON (json.dumps -> json.loads)
    raw_json = json.dumps(payload, ensure_ascii=False)
    validated_payload = json.loads(raw_json)

    mode = "w" if overwrite else "x"
    try:
        with open(PEMAIN_JSON, mode, encoding="utf-8") as f:
            json.dump(validated_payload, f, indent=2, ensure_ascii=False)
        return True
    except FileExistsError:
        return False
    except OSError as e:
        print(f"[ERROR] Gagal membuat {PEMAIN_JSON.name}: {e}")
        return False


def load_players():
    """Membaca data host & daftar pemain dari pemain.json menggunakan json.load()."""
    try:
        with open(PEMAIN_JSON, "r", encoding="utf-8") as f:
            data = json.load(f)
        host = _to_player(data["host"])
        others = [_to_player(d) for d in data["pemain"]]
        return host, others
    except FileNotFoundError:
        raise SystemExit(
            f"File {PEMAIN_JSON} tidak ditemukan. Jalankan 'python data_awal.py' terlebih dahulu."
        )
    except json.JSONDecodeError as e:
        raise SystemExit(f"Format JSON pada {PEMAIN_JSON.name} tidak valid: {e}")
    except (KeyError, ValueError, TypeError) as e:
        raise SystemExit(f"Isi data pada {PEMAIN_JSON.name} rusak/tidak sesuai: {e!r}")


def save_players(host: RoomPlayer, others: list):
    """Menyimpan pembaruan rank & bintang pemain ke pemain.json dengan mode 'w'."""
    _ensure_data_dir()
    data = {
        "host": _to_dict(host),
        "pemain": [_to_dict(p) for p in others],
    }
    try:
        with open(PEMAIN_JSON, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except OSError as e:
        print(f"Gagal menyimpan {PEMAIN_JSON.name}: {e}")


def add_player_to_json(new_player: RoomPlayer) -> bool:
    """Menambahkan 1 pemain baru ke pemain.json tanpa menimpa data yang sudah ada."""
    host, others = load_players()
    semua_nama = {host.nickname.lower()} | {p.nickname.lower() for p in others}
    if new_player.nickname.lower() in semua_nama:
        raise ValueError(f"Nickname '{new_player.nickname}' sudah terdaftar di {PEMAIN_JSON.name}.")
    others.append(new_player)
    save_players(host, others)
    return True


def read_players_summary() -> dict:
    """Membaca ringkasan isi pemain.json untuk pengecekan jumlah & daftar pemain."""
    host, others = load_players()
    semua = [host] + others
    return {
        "file": PEMAIN_JSON.name,
        "total_pemain": len(semua),
        "host": _to_dict(host),
        "daftar_nickname": [p.nickname for p in semua],
    }


# ==============================================================================
# BAGIAN TXT: LOGS (DIBIARKAN UNTUK DILANJUTKAN TEMAN TIM TXT)
# ==============================================================================

def write_log(lines):
    try:
        with open(LOG_TXT, "a", encoding="utf-8") as f:
            f.write("=== MATCH BARU ===\n")
            f.writelines(l + "\n" for l in lines)
    except OSError as e:
        print(f"Gagal menulis {LOG_TXT.name}: {e}")


def read_log(n: int = 3):
    try:
        with open(LOG_TXT, "r", encoding="utf-8") as f:
            baris = [line.rstrip("\n") for line in f.readlines()]
        return baris[-n:] if n else baris
    except FileNotFoundError:
        return []


# ==============================================================================
# BAGIAN CSV: RIWAYAT MATCH (DIBIARKAN UTUH UNTUK DILANJUTKAN TEMAN TIM CSV)
# ==============================================================================

def read_history():
    try:
        return pd.read_csv(RIWAYAT_CSV)
    except (FileNotFoundError, pd.errors.EmptyDataError):
        return pd.DataFrame(columns=KOLOM)


def add_history(match):
    df = read_history()
    row = {"match_id": len(df) + 1, "map": match.map.name, "hunter": match.hunter.name,
           "pemenang": match.winner, "durasi_detik": match.time,
           "survivor_kabur": sum(s.state == State.ESCAPED for s in match.survivors)}
    try:
        pd.concat([df, pd.DataFrame([row])], ignore_index=True).to_csv(RIWAYAT_CSV, index=False)
    except OSError as e:
        print(f"Gagal menulis {RIWAYAT_CSV.name}: {e}")