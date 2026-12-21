from copy import deepcopy
from dataclasses import dataclass

from models.matching_models import RoomPlayer
from models.reward_models import BonusSession, RewardHunter, RewardResult, RewardSurvivor
from models.session_models import GameSession, HasilMap, RotasiMap
from services import storage


RIWAYAT_SESI_MAKS = 30


class SessionManager:
    @staticmethod
    def rencana(pemain: RoomPlayer) -> GameSession:
        sesi = pemain.sesi
        if sesi is not None and not sesi.selesai:
            return sesi
        rotasi = RotasiMap(sesi.urutan_rotasi if sesi else None)
        maps = rotasi.pilih()
        return GameSession(sesi.nomor + 1 if sesi else 1, maps, rotasi.urutan, str(pemain.rank_system))

    @classmethod
    def mulai_atau_lanjut(cls, pemain: RoomPlayer) -> GameSession:
        pemain.sesi = cls.rencana(pemain)
        return pemain.sesi

    @staticmethod
    def catat_hasil_map(pemain: RoomPlayer, hasil: HasilMap) -> RewardResult | None:
        sesi = pemain.sesi
        if sesi is None or sesi.map_aktif != hasil.nama:
            raise ValueError("Hasil pertandingan tidak sesuai dengan map aktif.")
        sesi.hasil.append(hasil)
        if sesi.selesai:
            bonus = BonusSession.hitung(sesi.kemenangan)
            pemain.koin += bonus.koin
            pemain.xp += bonus.xp
            pemain.riwayat_sesi.append(sesi.ringkasan(str(pemain.rank_system), bonus.koin, bonus.xp))
            del pemain.riwayat_sesi[:-RIWAYAT_SESI_MAKS]
            return bonus
        return None


@dataclass(frozen=True)
class HasilPemain:
    peran: str
    menang: bool
    rank_awal: str
    rank_akhir: str
    tier_awal: int
    tier_akhir: int
    perubahan_poin: int
    reward: RewardResult


@dataclass(frozen=True)
class HasilPertandingan:
    pemain: dict[str, HasilPemain]
    bonus_session: RewardResult | None


def proses_hasil_match(
    match, peserta: list[RoomPlayer], semua_pemain: list[RoomPlayer], default_host_nickname: str,
    *, role_logs=(), pemain_session: RoomPlayer = None,
) -> HasilPertandingan:
    """Menghitung dan menyimpan hasil keenam pemain serta kemajuan session pengguna."""
    performa = match.performa_semua()
    if (match.winner not in ("HUNTER", "SURVIVOR") or len(peserta) != len(performa)
            or set(performa) != {p.nickname for p in peserta}):
        raise ValueError("Peserta dan pemenang diperlukan untuk menyimpan hasil pertandingan.")

    sesi = pemain_session.sesi if pemain_session else None
    if pemain_session is not None and (pemain_session not in peserta or sesi is None
                                        or sesi.map_aktif != match.map.name):
        raise ValueError("Pertandingan tidak sesuai dengan session aktif.")
    session_id, map_index = (sesi.nomor, sesi.indeks + 1) if sesi else (0, 0)
    snapshot = [deepcopy(p) for p in peserta]
    kalkulator = {"HUNTER": RewardHunter(), "SURVIVOR": RewardSurvivor()}
    hasil = {}
    bonus = None
    for p in peserta:
        rank = p.rank_system
        rank_awal, tier_awal, poin_awal = str(rank), rank.tier.value, rank.poin_total()
        peran = "HUNTER" if p.nickname == match.hunter.name else "SURVIVOR"
        menang = peran == match.winner
        reward = kalkulator[peran].hitung(menang, match.time, performa[p.nickname])
        if menang:
            rank.add_win(reward.poin_rank)
            p.total_menang += 1
        else:
            rank.add_loss(-reward.poin_rank)
            p.total_kalah += 1
        p.record_role(peran)
        p.koin += reward.koin
        p.xp += reward.xp
        p.riwayat_map[match.map.name] = p.riwayat_map.get(match.map.name, 0) + 1
        perubahan = rank.poin_total() - poin_awal
        hasil[p.nickname] = HasilPemain(
            peran, menang, rank_awal, str(rank), tier_awal, rank.tier.value, perubahan, reward,
        )
        if p is pemain_session:
            bonus = SessionManager.catat_hasil_map(
                p, HasilMap(match.map.name, peran, menang, perubahan, reward.koin, reward.xp),
            )

    try:
        storage.save_all_players(semua_pemain, default_host_nickname)
    except OSError:
        for p, sebelumnya in zip(peserta, snapshot):
            vars(p).update(vars(sebelumnya))
        raise
    storage.write_log(match.logs)
    storage.write_role_log(role_logs)
    storage.add_history(match, session_id=session_id, map_index=map_index)
    return HasilPertandingan(hasil, bonus)
