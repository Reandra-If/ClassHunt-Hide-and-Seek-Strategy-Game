"""Menghubungkan AuthService dengan daftar pemain yang sedang dipakai game."""
from models.matching_models import RankSystem, RoomPlayer
from services import storage
from services.auth_service import AuthService


def buat_auth_service(semua_pemain: list[RoomPlayer], host_nickname: str) -> AuthService:
    """AuthService yang membaca dan menulis objek pemain yang sama dengan milik App."""

    def muat() -> list[dict]:
        return [storage._to_dict(p) for p in semua_pemain]

    def simpan(daftar: list[dict]) -> None:
        per_nama = {p.nickname: p for p in semua_pemain}
        sebelumnya = [(p, p.email, p.password_hash) for p in semua_pemain]
        jumlah_awal = len(semua_pemain)
        for data in daftar:
            pemain = per_nama.get(data["nickname"])
            if pemain is None:
                semua_pemain.append(storage._to_player(data))
            else:  # hanya kredensial yang boleh diubah oleh AuthService
                pemain.email = data.get("email", "")
                pemain.password_hash = data.get("password_hash", "")
        try:
            storage.save_all_players(semua_pemain, host_nickname)
        except OSError:
            del semua_pemain[jumlah_awal:]
            for pemain, email, password_hash in sebelumnya:
                pemain.email, pemain.password_hash = email, password_hash
            raise

    def pemain_baru(nickname: str) -> dict:
        return storage._to_dict(RoomPlayer(nickname, RankSystem()))

    return AuthService(muat, simpan, buat_record_baru=pemain_baru)
