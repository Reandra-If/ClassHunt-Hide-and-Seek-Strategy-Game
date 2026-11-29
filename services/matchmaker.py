import time
from models.matching_models import Room, RoomPlayer
from services.game_match import Match

class Matchmaker:
    def __init__(self):
        self.queue = []

    def start_matching(self, room: Room):
        print(f"[MATCHMAKER] Room #{room.room_id} (Host: {room.host.nickname}, Rank: {room.highest_rank_level}) masuk antrean.")
        self.queue.append({'room': room, 'joined_time': time.time()})

    def process_queue(self, verbose: bool = False) -> Match:
        # Kumpulkan anggota dari room yang cocok
        pool = []
        for entry in list(self.queue):
            room = entry['room']
            for m in room.members:
                pool.append(m)
            if len(pool) >= 6:
                selected_players = pool[:6]
                print("[MATCHMAKER] 6 Pemain ditemukan! Semua pemain menekan 'READY'.")
                names = [p.nickname for p in selected_players]
                return Match(player_names=names, verbose=verbose)
        return None
