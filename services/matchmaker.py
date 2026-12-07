import random
import time
from models.matching_models import Room, RoomPlayer
from services.game_match import Match
from services.role_picker import pick_hunter


class Matchmaker:
    TARGET_PLAYERS = 6

    def __init__(self):
        self.queue = []
        self.last_matched_players: list[RoomPlayer] = []
        self.last_role_logs: list[str] = []

    def start_matching(self, room: Room):
        if not room.members or not room.is_rank_valid():
            return
        if any(entry["room"] is room for entry in self.queue):
            return
        print(
            f"[MATCHMAKER] Room #{room.room_id} (Host: {room.host.nickname}, "
            f"Anggota: {len(room.members)}, Rank: {room.lowest_rank_level}-{room.highest_rank_level}) masuk antrean."
        )
        self.queue.append({"room": room, "joined_time": time.time()})

    def cancel_matching(self, room: Room):
        self.queue = [entry for entry in self.queue if entry["room"] is not room]

    def _find_match_entries(self, must_include: Room = None) -> list[dict] | None:
        entries = sorted(self.queue, key=lambda e: e["joined_time"])

        awal_chosen: list = []
        awal_total = 0
        awal_min = awal_max = None
        awal_names: set = set()
        if must_include is not None:
            wajib = next((e for e in entries if e["room"] is must_include), None)
            if wajib is None:
                return None
            anggota = wajib["room"].members
            if not anggota or len(anggota) > self.TARGET_PLAYERS or not wajib["room"].is_rank_valid():
                return None
            entries = [e for e in entries if e is not wajib]
            awal_chosen = [wajib]
            awal_total = len(anggota)
            awal_min = wajib["room"].lowest_rank_level
            awal_max = wajib["room"].highest_rank_level
            awal_names = {m.nickname.lower() for m in anggota}
        n = len(entries)

        suffix_players = [0] * (n + 1)
        for i in range(n - 1, -1, -1):
            suffix_players[i] = suffix_players[i + 1] + len(entries[i]["room"].members)

        def backtrack(idx: int, chosen: list, total: int, min_tier: int | None, max_tier: int | None, used_names: set):
            if total == self.TARGET_PLAYERS:
                return list(chosen)
            if idx >= n or total > self.TARGET_PLAYERS:
                return None
            if total + suffix_players[idx] < self.TARGET_PLAYERS:
                return None

            for i in range(idx, n):
                entry = entries[i]
                room = entry["room"]
                members = room.members
                size = len(members)
                if size == 0 or total + size > self.TARGET_PLAYERS:
                    continue

                member_names = {m.nickname.lower() for m in members}
                if used_names & member_names:
                    continue

                r_min = room.lowest_rank_level
                r_max = room.highest_rank_level
                new_min = r_min if min_tier is None else min(min_tier, r_min)
                new_max = r_max if max_tier is None else max(max_tier, r_max)

                if (new_max - new_min) > 1:
                    continue

                chosen.append(entry)
                res = backtrack(
                    i + 1,
                    chosen,
                    total + size,
                    new_min,
                    new_max,
                    used_names | member_names,
                )
                if res is not None:
                    return res
                chosen.pop()

            return None

        return backtrack(0, awal_chosen, awal_total, awal_min, awal_max, awal_names)

    def process_queue(
        self,
        verbose: bool = False,
        seed=None,
        game_map=None,
        on_log=None,
        must_include: Room = None,
        controlled_name: str = None,
        item_user: dict = None,
    ) -> Match | None:
        matched_entries = self._find_match_entries(must_include)
        if not matched_entries:
            return None

        selected_players = [m for entry in matched_entries for m in entry["room"].members]
        rng = random.Random(seed)
        hunter_player, role_logs = pick_hunter(selected_players, rng=rng)

        names = [p.nickname for p in selected_players]
        match = Match(
            player_names=names,
            game_map=game_map,
            seed=seed,
            verbose=verbose,
            hunter_name=hunter_player.nickname,
            on_log=on_log,
            controlled_name=controlled_name,
            item_user=item_user,
        )

        matched_ids = {id(e) for e in matched_entries}
        self.queue = [e for e in self.queue if id(e) not in matched_ids]
        self.last_matched_players = selected_players
        self.last_role_logs = role_logs
        print("[MATCHMAKER] 6 Pemain ditemukan! Semua pemain menekan 'READY'.")

        formatted_role_logs = [f"[000s] {line}" for line in role_logs]
        match.logs = formatted_role_logs + match.logs
        if on_log is not None:
            for line in formatted_role_logs:
                on_log(line)
        elif verbose:
            for line in formatted_role_logs:
                print(line)

        return match
