from models.matching_models import Room
from services.matchmaker import Matchmaker
from services.storage import (
    PEMAIN_JSON,
    load_players,
    save_players,
    read_players_summary,
    write_log,
    read_log,
    read_history,
    add_history,
)
from data_awal import generate_pemain_json


def main():
    # Pastikan data pemain di pemain.json sudah ter-generate otomatis (minimal 10 data)
    if not PEMAIN_JSON.exists():
        generate_pemain_json()

    print("Simulasi Game hide and seek")
    host, calon_anggota = load_players()

    # 2. Membuat Room
    room = Room(host=host)

    for p in calon_anggota:
        success = room.add_member(p)
        if success:
            print(f"-> {p.nickname} ({p.rank_system}) berhasil bergabung ke Room.")
        else:
            alasan = "Room sudah penuh" if len(room.members) >= Room.MAX_SLOTS else "Selisih rank terlalu jauh"
            print(f"-> {p.nickname} gagal bergabung ({alasan}!).")

    # 3. Matchmaking
    matchmaker = Matchmaker()
    matchmaker.start_matching(room)

    match = matchmaker.process_queue(verbose=True)
    if match:
        print("\nMEMULAI PERTANDINGAN")
        winner = match.run()
        print(f"\nHASIL AKHIR: Pemenang Match adalah {winner}!")

        # Update Star/Rank Reward
        print("\nUPDATE RANK PLAYERS:")
        for p in room.members:
            adalah_hunter = (p.nickname == match.hunter.name)
            menang = (winner == "HUNTER") if adalah_hunter else (winner == "SURVIVOR")
            if menang:
                p.rank_system.add_win()
            else:
                p.rank_system.add_loss()
            peran = "Hunter" if adalah_hunter else "Survivor"
            print(f"{p.nickname} ({peran}): New Rank -> {p.rank_system}")

        save_players(host, calon_anggota)
        write_log(match.logs)
        add_history(match)

        print("\nRingkasan Pemain (JSON):", read_players_summary())
        print("\nRiwayat match terakhir (CSV):\n", read_history().tail(3).to_string(index=False))
        print("\nLog terakhir (TXT):", *read_log(3), sep="\n")


if __name__ == "__main__":
    main()