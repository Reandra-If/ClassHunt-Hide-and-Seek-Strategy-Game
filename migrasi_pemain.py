from __future__ import annotations

import argparse
import copy
import json
import os
import shutil
import tempfile
from pathlib import Path
from typing import Any

from services.auth_service import (
    PASSWORD_DUMMY_DEFAULT,
    TIER_RANK,
    buat_email_dummy,
    hash_password,
    normalisasi_username,
)

NAMA_DEPAN: tuple[str, ...] = (
    "Aditya", "Bima", "Citra", "Daffa", "Eka",
    "Fajar", "Galih", "Hana", "Ilham", "Joko",
    "Kirana", "Laras", "Mahesa", "Naila", "Omar",
    "Putri", "Qori", "Raka", "Sinta", "Taufik",
    "Utami", "Vino", "Wulan", "Yoga", "Zahra",
)

NAMA_BELAKANG_PER_TIER: dict[str, tuple[str, ...]] = {
    "Bronze": ("Pratama", "Saputra", "Hidayat"),
    "Silver": ("Nugroho", "Wijaya", "Santoso"),
    "Gold": ("Kusuma", "Mahendra", "Setiawan"),
    "Platinum": ("Permana", "Ramadhan", "Wibowo"),
    "Diamond": ("Maharani", "Putra", "Firmansyah"),
}

FIELD_POIN_KANDIDAT = ("poin_rank", "rank_points", "bintang", "star", "stars", "poin")
FIELD_RESET_NOL = (
    "menang", "kalah", "win", "wins", "lose", "losses",
    "xp", "total_match", "match_dimainkan", "total_menang", "total_kalah",
)
FIELD_KOLEKSI_KOSONG = (
    "inventaris", "inventory", "riwayat_peran", "role_history", "items",
    "riwayat_role", "riwayat_map", "item",
)


def _deteksi_struktur(data: Any) -> tuple[str, str | None, list[tuple[str | None, dict[str, Any]]]]:
    if isinstance(data, list):
        return "list", None, [(None, item) for item in data if isinstance(item, dict)]
    if isinstance(data, dict):
        for key_list in ("pemain", "players"):
            if isinstance(data.get(key_list), list):
                host = [data["host"]] if isinstance(data.get("host"), dict) else []
                return (
                    "wrapped_list",
                    key_list,
                    [(None, item) for item in host + data[key_list] if isinstance(item, dict)],
                )
        if all(isinstance(v, dict) for v in data.values()):
            return "dict_by_name", None, [(str(k), v) for k, v in data.items()]
    raise ValueError("Format pemain.json tidak dikenali (harus list atau dict pemain).")


def _deteksi_field(daftar_dict: list[dict[str, Any]], kandidat: tuple[str, ...], fallback: str) -> str:
    for item in daftar_dict:
        for key in kandidat:
            if key in item:
                return key
    return fallback


def _index_tier(nilai: Any) -> int | None:
    if isinstance(nilai, int) and not isinstance(nilai, bool):
        return nilai if 0 <= nilai < len(TIER_RANK) else None
    if isinstance(nilai, str):
        lower = nilai.strip().lower()
        for idx, nama in enumerate(TIER_RANK):
            if nama.lower() == lower:
                return idx
    return None


def _buat_username_unik(tier: str, dipakai: set[str], urut: int) -> str:
    belakang_list = NAMA_BELAKANG_PER_TIER[tier]
    for belakang in belakang_list:
        for depan in NAMA_DEPAN:
            calon = f"{depan} {belakang}"
            if calon not in dipakai:
                return calon
    i = max(1, urut)
    while True:
        calon = f"{tier} Player {i}"
        if calon not in dipakai:
            return calon
        i += 1


def _buat_record_bot(
    template: dict[str, Any],
    tier_idx: int,
    nomor_dalam_tier: int,
    field_username: str | None,
    field_rank: str,
    gaya_tier_int: bool,
    username: str,
    password_dummy: str,
) -> dict[str, Any]:
    akun = copy.deepcopy(template)

    for key in FIELD_KOLEKSI_KOSONG:
        if key in akun:
            if isinstance(akun[key], list):
                akun[key] = []
            elif isinstance(akun[key], dict):
                akun[key] = {}

    for key in FIELD_RESET_NOL:
        if key in akun and isinstance(akun[key], (int, float)) and not isinstance(akun[key], bool):
            akun[key] = 0

    for key in ("koin", "coins"):
        if key in akun and isinstance(akun[key], int) and not isinstance(akun[key], bool):
            akun[key] = 100

    for key in FIELD_POIN_KANDIDAT:
        if key in akun and isinstance(akun[key], int) and not isinstance(akun[key], bool):
            if akun[key] >= 10:
                akun[key] = tier_idx * 10 + (nomor_dalam_tier % 10)
            else:
                akun[key] = nomor_dalam_tier % 10

    if "sesi" in akun:
        akun["sesi"] = None

    akun[field_rank] = tier_idx if gaya_tier_int else TIER_RANK[tier_idx]
    if field_username is not None:
        akun[field_username] = username
    akun["email"] = buat_email_dummy(username)
    akun["password_hash"] = hash_password(password_dummy)
    return akun


def migrasi_data_pemain(
    data_raw: Any,
    min_per_rank: int = 50,
    password_dummy: str = PASSWORD_DUMMY_DEFAULT,
    field_username_override: str | None = None,
    field_rank_override: str | None = None,
) -> tuple[Any, dict[str, Any]]:
    mode, wrap_key, entries = _deteksi_struktur(data_raw)
    semua_dict = [copy.deepcopy(v) for _, v in entries]
    semua_key = [k for k, _ in entries]

    if mode == "dict_by_name":
        punya_field_nama = any(
            k in d for d in semua_dict for k in ("username", "nickname", "nama")
        )
        field_username = (
            field_username_override
            or (_deteksi_field(semua_dict, ("username", "nickname", "nama"), "nickname") if punya_field_nama else None)
        )
    else:
        field_username = field_username_override or _deteksi_field(
            semua_dict, ("username", "nickname", "nama"), "nickname"
        )

    field_rank = field_rank_override or _deteksi_field(semua_dict, ("rank", "tier"), "rank")
    if semua_dict and not any(field_rank in d for d in semua_dict):
        raise ValueError(
            f"Field rank '{field_rank}' tidak ditemukan. Jalankan dengan --field-rank <nama_field>."
        )

    gaya_tier_int = False
    for d in semua_dict:
        val = d.get(field_rank)
        if isinstance(val, int) and not isinstance(val, bool):
            gaya_tier_int = True
            break

    dipakai: set[str] = set()
    jumlah_per_tier = [0] * len(TIER_RANK)
    sample_per_tier: dict[int, dict[str, Any]] = {}
    jumlah_kredensial_dilengkapi = 0

    for k, akun in zip(semua_key, semua_dict):
        nama_sumber = (
            str(akun.get(field_username, k or ""))
            if field_username is not None
            else str(k or "")
        )
        uname = normalisasi_username(nama_sumber)
        dipakai.add(uname)

        diubah = False
        if not str(akun.get("email", "") or "").strip():
            akun["email"] = buat_email_dummy(uname)
            diubah = True
        if not str(akun.get("password_hash", "") or "").strip():
            akun["password_hash"] = hash_password(password_dummy)
            diubah = True
        if diubah:
            jumlah_kredensial_dilengkapi += 1

        idx = _index_tier(akun.get(field_rank))
        if idx is not None:
            jumlah_per_tier[idx] += 1
            sample_per_tier.setdefault(idx, copy.deepcopy(akun))

    template_umum = (
        copy.deepcopy(semua_dict[0])
        if semua_dict
        else {
            field_rank: 0 if gaya_tier_int else TIER_RANK[0],
            "poin_rank": 0,
            "koin": 100,
            "xp": 0,
            "menang": 0,
            "kalah": 0,
            "inventaris": {},
            "riwayat_peran": [],
        }
    )

    tambahan_baru: list[tuple[str, dict[str, Any]]] = []
    contoh_per_tier: dict[str, dict[str, Any]] = {}
    for tier_idx, nama_tier in enumerate(TIER_RANK):
        kurang = max(0, min_per_rank - jumlah_per_tier[tier_idx])
        template = sample_per_tier.get(tier_idx, template_umum)
        for n in range(kurang):
            uname = _buat_username_unik(nama_tier, dipakai, n + 1)
            dipakai.add(uname)
            akun_baru = _buat_record_bot(
                template=template,
                tier_idx=tier_idx,
                nomor_dalam_tier=jumlah_per_tier[tier_idx] + n,
                field_username=field_username,
                field_rank=field_rank,
                gaya_tier_int=gaya_tier_int,
                username=uname,
                password_dummy=password_dummy,
            )
            tambahan_baru.append((uname, akun_baru))
            if nama_tier not in contoh_per_tier:
                contoh_per_tier[nama_tier] = akun_baru
        jumlah_per_tier[tier_idx] += kurang

    if mode == "list":
        hasil: Any = semua_dict + [item for _, item in tambahan_baru]
    elif mode == "wrapped_list":
        hasil = copy.deepcopy(data_raw)
        lama = semua_dict
        if isinstance(data_raw.get("host"), dict):
            hasil["host"], lama = semua_dict[0], semua_dict[1:]
        hasil[wrap_key] = lama + [item for _, item in tambahan_baru]
    else:
        hasil = {}
        for k, akun in zip(semua_key, semua_dict):
            hasil[k] = akun
        for uname, akun_baru in tambahan_baru:
            hasil[uname] = akun_baru

    laporan = {
        "mode_json": mode,
        "field_username": field_username or "<key_dict>",
        "field_rank": field_rank,
        "kredensial_lama_dilengkapi": jumlah_kredensial_dilengkapi,
        "pemain_baru_ditambahkan": len(tambahan_baru),
        "total_per_tier": dict(zip(TIER_RANK, jumlah_per_tier)),
        "total_pemain": sum(jumlah_per_tier),
        "contoh_per_tier": contoh_per_tier,
    }
    return hasil, laporan


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Migrasi kredensial dummy & tambah pemain hingga >=50 per rank."
    )
    parser.add_argument("--file", default="data/pemain.json", help="Lokasi pemain.json")
    parser.add_argument("--min-per-rank", type=int, default=50)
    parser.add_argument("--password-dummy", default=PASSWORD_DUMMY_DEFAULT)
    parser.add_argument("--field-username", default=None)
    parser.add_argument("--field-rank", default=None)
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Simpan perubahan ke file (tanpa flag ini hanya pratinjau).",
    )
    args = parser.parse_args()

    path = Path(args.file)
    if not path.exists():
        raise FileNotFoundError(f"File tidak ditemukan: {path}")

    data_raw = json.loads(path.read_text(encoding="utf-8"))
    hasil, laporan = migrasi_data_pemain(
        data_raw,
        min_per_rank=args.min_per_rank,
        password_dummy=args.password_dummy,
        field_username_override=args.field_username,
        field_rank_override=args.field_rank,
    )

    print("=== RINGKASAN MIGRASI ===")
    print(f"Struktur JSON     : {laporan['mode_json']}")
    print(f"Field username    : {laporan['field_username']}")
    print(f"Field rank        : {laporan['field_rank']}")
    print(f"Akun lama diisi   : {laporan['kredensial_lama_dilengkapi']}")
    print(f"Pemain ditambah   : {laporan['pemain_baru_ditambahkan']}")
    print(f"Jumlah per tier   : {laporan['total_per_tier']}")
    print(f"Total pemain      : {laporan['total_pemain']}")

    if laporan["contoh_per_tier"]:
        tier_contoh, akun_contoh = next(iter(laporan["contoh_per_tier"].items()))
        ringkas = {k: v for k, v in akun_contoh.items() if k != "password_hash"}
        print(f"Contoh ({tier_contoh}) : {ringkas}")

    if not args.apply:
        print("\n[DRY-RUN] File belum diubah. Jika sudah sesuai, jalankan ulang dengan --apply.")
        return

    backup_path = path.with_suffix(path.suffix + ".bak")
    shutil.copy2(path, backup_path)

    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as tmp_file:
            json.dump(hasil, tmp_file, indent=2, ensure_ascii=False)
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise

    print(f"\n[SELESAI] Tersimpan ke {path} (cadangan: {backup_path})")


if __name__ == "__main__":
    main()