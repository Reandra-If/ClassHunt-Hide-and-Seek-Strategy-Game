import json
import re
from dataclasses import asdict
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd
from models.enums import RankTier, State
from models.matching_models import RankSystem, RoomPlayer
from models.session_models import GameSession

DATA = Path(__file__).resolve().parent.parent / "data"
PEMAIN_JSON = DATA / "pemain.json"
SKILL_TXT = DATA / "log_skill.txt"
ROLE_TXT = DATA / "log_role.txt"
LOG_TXT = SKILL_TXT  # Alias kompatibilitas
RIWAYAT_CSV = DATA / "riwayat_match.csv"
KOLOM_SESSION = ["session_id", "map_index"]
KOLOM = ["match_id", "map", "hunter", "pemenang", "durasi_detik", "survivor_kabur", *KOLOM_SESSION]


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
    riwayat_role = d.get("riwayat_role", [])
    if riwayat_role is None:
        riwayat_role = []
    if not isinstance(riwayat_role, list):
        raise TypeError(f"Field 'riwayat_role' milik '{d['nickname']}' harus berupa list.")
    return RoomPlayer(
        d["nickname"],
        RankSystem(RankTier[tier_name], stars),
        recent_roles=riwayat_role,
        koin=d.get("koin", 0),
        xp=d.get("xp", 0),
        total_menang=d.get("total_menang", 0),
        total_kalah=d.get("total_kalah", 0),
        riwayat_map=d.get("riwayat_map"),
        sesi=GameSession.dari_dict(d["sesi"]) if d.get("sesi") else None,
        inventaris=d.get("item"),
        email=d.get("email", ""),
        password_hash=d.get("password_hash", ""),
        riwayat_sesi=d.get("riwayat_sesi"),
    )


def _to_dict(p: RoomPlayer) -> dict:
    return {
        "nickname": p.nickname,
        "tier": p.rank_system.tier.name,
        "stars": p.rank_system.stars,
        "riwayat_role": list(p.recent_roles),
        "koin": p.koin,
        "xp": p.xp,
        "total_menang": p.total_menang,
        "total_kalah": p.total_kalah,
        "riwayat_map": dict(p.riwayat_map),
        "sesi": {**asdict(p.sesi), "indeks": p.sesi.indeks} if p.sesi is not None else None,
        "item": dict(p.inventaris),
        "email": p.email,
        "password_hash": p.password_hash,
        "riwayat_sesi": list(p.riwayat_sesi),
    }


def init_players_json(payload: dict, overwrite: bool = False) -> bool:
    """Membuat file pemain.json dari dictionary hasil generate (bukan ketik manual)."""
    _ensure_data_dir()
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


def get_all_players() -> list[RoomPlayer]:
    """Mengembalikan seluruh pemain terdaftar (host + pemain lainnya) sebagai satu list."""
    host, others = load_players()
    return [host] + others


def find_player_by_nickname(nickname: str) -> RoomPlayer | None:
    """Mencari pemain terdaftar berdasarkan nickname (tidak peka huruf besar-kecil)."""
    target = str(nickname).strip().lower()
    if not target:
        return None
    for p in get_all_players():
        if p.nickname.lower() == target:
            return p
    return None


def save_players(host: RoomPlayer, others: list):
    """Mengganti pemain.json setelah seluruh data baru berhasil ditulis."""
    _ensure_data_dir()
    data = {
        "host": _to_dict(host),
        "pemain": [_to_dict(p) for p in others],
    }
    sementara = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=PEMAIN_JSON.parent, delete=False,
        ) as f:
            sementara = Path(f.name)
            json.dump(data, f, indent=2, ensure_ascii=False)
        sementara.replace(PEMAIN_JSON)
    finally:
        if sementara is not None:
            sementara.unlink(missing_ok=True)


def save_all_players(all_players: list[RoomPlayer], default_host_nickname: str = None):
    """Menyimpan seluruh daftar pemain ke pemain.json dengan tetap mempertahankan struktur host/pemain."""
    if not all_players:
        return
    host_player = None
    if default_host_nickname:
        for p in all_players:
            if p.nickname == default_host_nickname:
                host_player = p
                break
    if host_player is None:
        host_player = all_players[0]
    others = [p for p in all_players if p is not host_player]
    save_players(host_player, others)


def add_player_to_json(new_player: RoomPlayer) -> bool:
    """Menambahkan 1 pemain baru ke pemain.json tanpa menimpa data yang sudah ada."""
    host, others = load_players()
    semua_nama = {host.nickname} | {p.nickname for p in others}
    if new_player.nickname in semua_nama:
        raise ValueError(f"Nickname '{new_player.nickname}' sudah terdaftar di {PEMAIN_JSON.name}.")
    others.append(new_player)
    save_players(host, others)
    return True


def read_players_summary() -> dict:
    """Membaca ringkasan isi pemain.json beserta urutan peringkat teratas."""
    host, others = load_players()
    semua = [host] + others
    urutan = sorted(
        semua,
        key=lambda p: (p.rank_system.tier.value, p.rank_system.stars),
        reverse=True,
    )
    return {
        "file": PEMAIN_JSON.name,
        "total_pemain": len(semua),
        "host": {k: v for k, v in _to_dict(host).items() if k not in ("email", "password_hash")},
        "top_3_rank": [
            {"peringkat": i, "nickname": p.nickname, "rank": str(p.rank_system)}
            for i, p in enumerate(urutan[:3], start=1)
        ],
    }


def _deteksi_jenis_skill(baris: str) -> str:
    """Mengklasifikasikan nama skill dari satu baris log [SKILL]."""
    if "Speed Boost" in baris:
        return "Speed Boost"
    if "menyembuhkan" in baris:
        return "Heal"
    if "menyenter" in baris:
        return "Senter (Flashlight)"
    if "mengaktifkan Dash" in baris:
        return "Dash"
    if "meng-stun survivor" in baris:
        return "Hunter Stun"
    if "menjadi transparan" in baris:
        return "Invisibility"
    return "Lainnya"


_POLA_NAMA_SKILL = re.compile(
    r"\[SKILL\] (.+?) (?:\(Hunter\) )?(?:mengaktifkan|menyembuhkan|menyenter|meng-stun|menjadi) "
)


def write_skill_log(lines: list, header: str = "=== SESI PENGGUNAAN SKILL ===",
                    overwrite: bool = False, sertakan_item: bool = False) -> int:
    """Menyimpan penggunaan skill dan, bila diminta, item ke log_skill.txt."""
    _ensure_data_dir()
    skill_lines = [
        line.strip() for line in lines
        if "[SKILL]" in line or (sertakan_item and "[ITEM]" in line)
    ]
    if not skill_lines:
        return 0

    mode = "w" if overwrite else "a"
    try:
        with open(SKILL_TXT, mode, encoding="utf-8") as f:
            print(header, file=f)
            f.writelines(baris + "\n" for baris in skill_lines)
        return len(skill_lines)
    except OSError as e:
        print(f"[ERROR] Gagal menulis {SKILL_TXT.name}: {e}")
        return 0


def write_role_log(lines: list, header: str = "=== SESI PENENTUAN ROLE ===", overwrite: bool = False) -> int:
    """Menyimpan catatan penyaringan & undian role ke data/log_role.txt."""
    _ensure_data_dir()
    role_lines = [line.strip() for line in lines if line and line.strip()]
    if not role_lines:
        return 0

    mode = "w" if overwrite else "a"
    try:
        with open(ROLE_TXT, mode, encoding="utf-8") as f:
            print(header, file=f)
            f.writelines(baris + "\n" for baris in role_lines)
        return len(role_lines)
    except OSError as e:
        print(f"[ERROR] Gagal menulis {ROLE_TXT.name}: {e}")
        return 0


def read_role_log(n: int = 10) -> list:
    """Membaca n baris terakhir log penentuan role dari data/log_role.txt."""
    try:
        with open(ROLE_TXT, "r", encoding="utf-8") as f:
            baris = [
                b.rstrip("\n")
                for b in f.readlines()
                if b.strip() and not b.startswith("===")
            ]
        return baris[-n:] if n else baris
    except FileNotFoundError:
        return []
    except OSError as e:
        print(f"[ERROR] Gagal membaca {ROLE_TXT.name}: {e}")
        return []


def read_skill_log(n: int = 5) -> list:
    """Membaca n baris terakhir log penggunaan skill menggunakan readline() dan readlines()."""
    try:
        with open(SKILL_TXT, "r", encoding="utf-8") as f:
            _header_pertama = f.readline()
            sisa_baris = f.readlines()
        catatan_skill = [
            b.rstrip("\n") for b in sisa_baris
            if "[SKILL]" in b
        ]
        return catatan_skill[-n:] if n else catatan_skill
    except FileNotFoundError:
        return []
    except OSError as e:
        print(f"[ERROR] Gagal membaca {SKILL_TXT.name}: {e}")
        return []


def summarize_skill_logs() -> dict:
    """Menganalisis frekuensi penggunaan tiap skill dari log_skill.txt dengan iterasi baris."""
    try:
        with open(SKILL_TXT, "r", encoding="utf-8") as f:
            cuplikan_awal = f.read(60).replace("\n", " ")
            f.seek(0)

            total_pemakaian = 0
            frekuensi_skill = {}
            pemain_teraktif = {}

            for baris in f:
                teks = baris.strip()
                if not teks or teks.startswith("===") or "[SKILL]" not in teks:
                    continue
                total_pemakaian += 1

                jenis = _deteksi_jenis_skill(teks)
                frekuensi_skill[jenis] = frekuensi_skill.get(jenis, 0) + 1

                cocok = _POLA_NAMA_SKILL.search(teks)
                if cocok:
                    nama_pemain = cocok.group(1)  # nama boleh mengandung spasi
                    pemain_teraktif[nama_pemain] = pemain_teraktif.get(nama_pemain, 0) + 1

        top_pemain = max(pemain_teraktif.items(), key=lambda x: x[1]) if pemain_teraktif else ("-", 0)
        return {
            "file": SKILL_TXT.name,
            "preview_60_karakter": cuplikan_awal,
            "total_penggunaan_skill": total_pemakaian,
            "frekuensi_per_skill": frekuensi_skill,
            "pemain_paling_sering_skill": {"nickname": top_pemain[0], "jumlah": top_pemain[1]},
        }
    except FileNotFoundError:
        return {"file": SKILL_TXT.name, "total_penggunaan_skill": 0, "frekuensi_per_skill": {}}
    except OSError as e:
        print(f"[ERROR] Gagal menganalisis {SKILL_TXT.name}: {e}")
        return {"file": SKILL_TXT.name, "total_penggunaan_skill": 0, "frekuensi_per_skill": {}}


def write_log(lines):
    return write_skill_log(lines, sertakan_item=True)


def read_log(n: int = 3):
    return read_skill_log(n)


def read_history() -> pd.DataFrame:
    """Membaca data riwayat match dari CSV menjadi DataFrame menggunakan pd.read_csv()."""
    try:
        return _isi_kolom_session(pd.read_csv(RIWAYAT_CSV))
    except (FileNotFoundError, pd.errors.EmptyDataError):
        return pd.DataFrame(columns=KOLOM)
    except OSError as e:
        print(f"[ERROR] Gagal membaca {RIWAYAT_CSV.name}: {e}")
        return pd.DataFrame(columns=KOLOM)


def _isi_kolom_session(df: pd.DataFrame) -> pd.DataFrame:
    for kolom in KOLOM_SESSION:
        df[kolom] = df[kolom].fillna(0).astype(int) if kolom in df else 0
    return df


def save_bulk_history(records: list, overwrite: bool = False) -> bool:
    """Menyimpan banyak data riwayat match sekaligus (List of Dicts) ke CSV via DataFrame.to_csv()."""
    _ensure_data_dir()
    df_baru = _isi_kolom_session(pd.DataFrame(records, columns=KOLOM))
    try:
        if overwrite or not RIWAYAT_CSV.exists():
            df_gabung = df_baru
        else:
            df_lama = read_history()
            df_gabung = pd.concat([df_lama, df_baru], ignore_index=True)
        df_gabung["match_id"] = range(1, len(df_gabung) + 1)
        df_gabung.to_csv(RIWAYAT_CSV, index=False)
        return True
    except (OSError, KeyError, ValueError) as e:
        print(f"[ERROR] Gagal menyimpan massal ke {RIWAYAT_CSV.name}: {e}")
        return False


def add_history(match, session_id: int = 0, map_index: int = 0):
    """Menambahkan 1 baris hasil pertandingan terbaru ke riwayat_match.csv."""
    _ensure_data_dir()
    df = read_history()
    row = {
        "match_id": len(df) + 1,
        "map": match.map.name,
        "hunter": match.hunter.name,
        "pemenang": match.winner,
        "durasi_detik": match.time,
        "survivor_kabur": sum(s.state == State.ESCAPED for s in match.survivors),
        "session_id": session_id,
        "map_index": map_index,
    }
    try:
        pd.concat([df, pd.DataFrame([row])], ignore_index=True).to_csv(RIWAYAT_CSV, index=False)
    except OSError as e:
        print(f"[ERROR] Gagal menulis {RIWAYAT_CSV.name}: {e}")


def analyze_history() -> dict:
    """Mengeksplorasi dan menganalisis riwayat_match.csv menggunakan fitur Pandas."""
    df = read_history()
    if df.empty:
        return {"file": RIWAYAT_CSV.name, "total_match": 0}

    df_analisis = df.copy()
    df_analisis["survivor_eliminasi"] = 5 - df_analisis["survivor_kabur"]

    match_pertama = df_analisis.iloc[0].to_dict()
    label_terakhir = df_analisis.index[-1]
    match_terakhir = df_analisis.loc[
        label_terakhir, ["match_id", "hunter", "pemenang", "durasi_detik"]
    ].to_dict()

    menang_hunter = df_analisis[df_analisis["pemenang"] == "HUNTER"]
    menang_survivor = df_analisis[df_analisis["pemenang"] == "SURVIVOR"]

    total_durasi = int(df_analisis["durasi_detik"].sum())
    rata_durasi = round(float(df_analisis["durasi_detik"].mean()), 2)
    total_kabur = int(df_analisis["survivor_kabur"].sum())
    rata_kabur = round(float(df_analisis["survivor_kabur"].mean()), 2)
    persen_hunter = round((len(menang_hunter) / len(df_analisis)) * 100, 1)

    return {
        "file": RIWAYAT_CSV.name,
        "total_match": len(df_analisis),
        "kolom": list(df_analisis.columns),
        "tipe_data": {k: str(v) for k, v in df_analisis.dtypes.items()},
        "head_3": df_analisis.head(3).to_dict(orient="records"),
        "tail_3": df_analisis.tail(3).to_dict(orient="records"),
        "match_pertama_iloc": match_pertama,
        "match_terakhir_loc": match_terakhir,
        "jumlah_menang_hunter": len(menang_hunter),
        "jumlah_menang_survivor": len(menang_survivor),
        "win_rate_hunter_persen": persen_hunter,
        "total_durasi_detik": total_durasi,
        "rata_rata_durasi_detik": rata_durasi,
        "total_survivor_kabur": total_kabur,
        "rata_rata_survivor_kabur": rata_kabur,
    }
