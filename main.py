from models.enums import RankTier
from models.matching_models import RankSystem, RoomPlayer, Room, Character, Item
from services.matchmaker import Matchmaker

def main():
    print("Simulasi Game hide and seek")
    p1 = RoomPlayer("Putri", RankSystem(RankTier.GOLD, 1))
    
    calon_anggota = [
        RoomPlayer("Bob", RankSystem(RankTier.GOLD, 3)),
        RoomPlayer("Charlie", RankSystem(RankTier.SILVER, 8)),
        RoomPlayer("Diana", RankSystem(RankTier.BRONZE, 1)),
        RoomPlayer("Eve", RankSystem(RankTier.GOLD, 6)),
        RoomPlayer("Frank", RankSystem(RankTier.BRONZE, 7)),
        RoomPlayer("Reandra", RankSystem(RankTier.SILVER, 9)),
        RoomPlayer("Nabil", RankSystem(RankTier.PLATINUM, 9))
    ]

    # 2. Membuat Room
    room = Room(host=p1)
    print(f"Room dibuat oleh Host {room.host.nickname}. Slot 1 = Host.")

    for p in calon_anggota:
        success = room.add_member(p)
        if success:
            print(f"-> {p.nickname} ({p.rank_system}) berhasil bergabung ke Room.")
        else:
            print(f"-> {p.nickname} gagal bergabung (Selisih rank terlalu jauh!).")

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
            if winner == "SURVIVOR":
                p.rank_system.add_win()
            else:
                p.rank_system.add_loss()
            print(f"{p.nickname}: New Rank -> {p.rank_system}")

if __name__ == "__main__":
    main()
