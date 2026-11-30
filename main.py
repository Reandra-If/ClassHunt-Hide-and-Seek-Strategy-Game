from models.matching_models import Room
from services.matchmaker import Matchmaker
from services.storage import (
    PEMAIN_JSON,
    RIWAYAT_CSV,
    SKILL_TXT,
    add_history,
    analyze_history,
    load_players,
    read_history,
    read_players_summary,
    read_skill_log,
    save_players,
    summarize_skill_logs,
    write_skill_log,
)
from data_awal import generate_csv_dan_txt_awal, generate_pemain_json


def main():
    # 1. Pastikan data awal JSON, CSV, dan TXT sudah tersedia secara otomatis
    if not PEMAIN_JSON.exists():
        generate_pemain_json()
    if not RIWAYAT_CSV.exists() or not SKILL_TXT.exists():
        generate_csv_dan_txt_awal()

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
        jumlah_skill = write_skill_log(match.logs, header="=== MATCH UTAMA (MAIN.PY) ===")
        add_history(match)

        ringkasan_json = read_players_summary()
        print("\n=== RINGKASAN PEMAIN (JSON) ===")
        print(f"Total Pemain: {ringkasan_json['total_pemain']} | Host: {ringkasan_json['host']['nickname']}")
        print("Top 3 Peringkat:", ringkasan_json["top_3_rank"])

        statistik_csv = analyze_history()
        print("\n=== STATISTIK RIWAYAT MATCH (CSV) ===")
        print(
            f"Total Match: {statistik_csv['total_match']} | "
            f"Hunter Menang: {statistik_csv['jumlah_menang_hunter']} ({statistik_csv['win_rate_hunter_persen']}%) | "
            f"Survivor Menang: {statistik_csv['jumlah_menang_survivor']}"
        )
        print(
            f"Rata-rata Durasi: {statistik_csv['rata_rata_durasi_detik']}s | "
            f"Total Durasi: {statistik_csv['total_durasi_detik']}s | "
            f"Rata-rata Survivor Kabur: {statistik_csv['rata_rata_survivor_kabur']}"
        )
        print("3 Riwayat Match Terakhir:")
        print(read_history().tail(3).to_string(index=False))

        rekap_txt = summarize_skill_logs()
        print("\n=== REKAP PENGGUNAAN SKILL (TXT) ===")
        print(f"Skill Tercatat di Match Ini: {jumlah_skill} | Total Semua Sesi: {rekap_txt['total_penggunaan_skill']}")
        print("Frekuensi per Skill:", rekap_txt["frekuensi_per_skill"])
        print("Pemain Paling Sering Pakai Skill:", rekap_txt["pemain_paling_sering_skill"])
        print("5 Log Penggunaan Skill Terakhir:")
        print(*read_skill_log(5), sep="\n")


if __name__ == "__main__":
    main()