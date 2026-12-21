import math
import re
import tkinter as tk

import customtkinter as ctk

from gui import tema


class PanelHasil(tk.Frame):
    """Panel pop-up hasil pertandingan (gaya papan kayu) di tengah peta."""

    LEBAR = 470
    TINGGI = 338
    WARNA_PAPAN_TOMBOL = "#8c5f36"

    def __init__(self, master, on_lobby, on_lihat_peta, on_lanjut):
        super().__init__(master, bg=tema.BG_DEEP, bd=0, highlightthickness=0)
        self._canvas = tk.Canvas(
            self,
            width=self.LEBAR,
            height=self.TINGGI,
            bg=tema.BG_DEEP,
            bd=0,
            highlightthickness=0,
        )
        self._canvas.pack()

        font_btn = ctk.CTkFont(family="Segoe UI", size=12, weight="bold")
        self.btn_lobby = ctk.CTkButton(
            self._canvas,
            text="Lobby",
            command=on_lobby,
            height=36,
            corner_radius=6,
            fg_color="#2a3140",
            hover_color="#3b4459",
            bg_color=self.WARNA_PAPAN_TOMBOL,
            border_width=2,
            border_color="#1c1714",
            text_color="#ffffff",
            font=font_btn,
        )
        self.btn_lihat_peta = ctk.CTkButton(
            self._canvas,
            text="Lihat Peta",
            command=on_lihat_peta,
            height=36,
            corner_radius=6,
            fg_color="#2a3140",
            hover_color="#3b4459",
            bg_color=self.WARNA_PAPAN_TOMBOL,
            border_width=2,
            border_color="#1c1714",
            text_color="#ffffff",
            font=font_btn,
        )
        self.btn_lanjut = ctk.CTkButton(
            self._canvas,
            text="Map Berikutnya",
            command=on_lanjut,
            height=36,
            corner_radius=6,
            fg_color="#4cb848",
            hover_color="#5fd05b",
            bg_color=self.WARNA_PAPAN_TOMBOL,
            border_width=2,
            border_color="#1c1714",
            text_color="#ffffff",
            font=font_btn,
        )

    def tampilkan(self, hasil, match, session_label, ringkasan, bisa_lanjut):
        data = self._urai_data(hasil, match, session_label, ringkasan)
        self._gambar(hasil, data, bisa_lanjut)
        self.tampilkan_ulang()

    def tampilkan_ulang(self):
        self.place(relx=0.5, rely=0.46, anchor="center")
        self.lift()

    def sembunyikan(self):
        self.place_forget()

    @staticmethod
    def _urai_data(hasil, match, session_label, ringkasan):
        teks_ringkasan = str(ringkasan or "").strip()

        pemenang_mentah = str(getattr(match.winner, "value", match.winner)).strip().lower()
        if pemenang_mentah.startswith("hunter"):
            pemenang_label = "Hunter"
        elif pemenang_mentah.startswith("survivor"):
            pemenang_label = "Survivor"
        else:
            pemenang_label = pemenang_mentah.title() or "-"
        peran_kamu = "Hunter" if match.controlled_player is match.hunter else "Survivor"
        pemenang_line = f"Pemenang: {pemenang_label} · Kamu sebagai {peran_kamu}"

        # Cari info jumlah map yang dimenangkan (mis. "1/3 map dimenangkan")
        bintang = 1 if hasil == "menang" else 0
        total_bintang = 3
        session_line = session_label
        m_map = re.search(r"(\d+)\s*/\s*(\d+)\s*map\s*dimenangkan", teks_ringkasan, re.IGNORECASE)
        if m_map:
            bintang = int(m_map.group(1))
            total_bintang = max(1, min(5, int(m_map.group(2))))
            m_sesi = re.search(r"Session\s*#\d+", session_label, re.IGNORECASE)
            prefix = m_sesi.group(0) if m_sesi else session_label.split("—")[0].strip()
            session_line = f"{prefix}: {m_map.group(1)}/{m_map.group(2)} map dimenangkan"

        # Cari koin & XP dari teks ringkasan
        reward_parts = []
        m_koin = re.search(r"([+-]?\d+)\s*koin", teks_ringkasan, re.IGNORECASE)
        if m_koin:
            nilai = int(m_koin.group(1))
            reward_parts.append(f"{nilai:+d} koin")
        m_xp = re.search(r"([+-]?\d+)\s*XP", teks_ringkasan, re.IGNORECASE)
        if m_xp:
            nilai = int(m_xp.group(1))
            reward_parts.append(f"{nilai:+d} XP")
        reward_line = "   ".join(reward_parts)

        # Cari baris perubahan rank / poin
        potongan = [p.strip() for p in re.split(r"[\n|]+", teks_ringkasan) if p.strip()]
        rank_line = ""
        pesan_bawah = ""
        for p in potongan:
            pl = p.lower()
            if not rank_line and ("poin" in pl or "→" in p or "->" in p):
                rank_line = p
            elif not pesan_bawah and ("pertahankan" in pl or "coba lagi" in pl or "semangat" in pl or "bagus" in pl):
                pesan_bawah = p

        if not reward_line and not rank_line:
            pesan_bawah = teks_ringkasan
        elif not pesan_bawah:
            pesan_bawah = (
                "Pertahankan permainanmu!"
                if hasil == "menang"
                else "Coba lagi di map berikutnya!"
            )

        return {
            "bintang": max(0, min(total_bintang, bintang)),
            "total_bintang": total_bintang,
            "session_line": session_line,
            "pemenang_line": pemenang_line,
            "reward_line": reward_line,
            "rank_line": rank_line,
            "pesan_bawah": pesan_bawah,
        }

    def _gambar(self, hasil, data, bisa_lanjut):
        c = self._canvas
        c.delete("all")
        cx = self.LEBAR / 2

        # Dimensi papan kayu utama
        bx1, by1, bx2, by2 = 12, 26, 458, 326
        c.create_rectangle(bx1 + 4, by1 + 5, bx2 + 4, by2 + 5, fill="#111622", outline="")
        c.create_rectangle(bx1 - 2, by1 - 2, bx2 + 2, by2 + 2, fill="#1c1714", outline="")

        papan = [
            (26, 76, "#9a6a3f"),
            (76, 126, "#8e6037"),
            (126, 176, "#97683e"),
            (176, 226, "#8e6037"),
            (226, 264, "#9a6a3f"),
            (264, 326, self.WARNA_PAPAN_TOMBOL),
        ]
        for y1, y2, warna in papan:
            c.create_rectangle(bx1, y1, bx2, y2, fill=warna, outline="")
            c.create_line(bx1, y1, bx2, y1, fill="#b48354", width=1)
            c.create_line(bx1, y2 - 1, bx2, y2 - 1, fill="#5e3d21", width=2)

        # Siku batu di 4 sudut luar
        self._gambar_siku(c, bx1 - 2, by1 - 2, 1, 1)
        self._gambar_siku(c, bx2 + 2, by1 - 2, -1, 1)
        self._gambar_siku(c, bx1 - 2, by2 + 2, 1, -1)
        self._gambar_siku(c, bx2 + 2, by2 + 2, -1, -1)

        # Kotak dalam tempat informasi hasil
        ix1, iy1, ix2, iy2 = 38, 72, 432, 258
        c.create_rectangle(ix1, iy1, ix2, iy2, fill="#7f6048", outline="#cbb8a4", width=2)
        for rx, ry in ((ix1 + 8, iy1 + 8), (ix2 - 8, iy1 + 8), (ix1 + 8, iy2 - 8), (ix2 - 8, iy2 - 8)):
            c.create_oval(rx - 3, ry - 3, rx + 3, ry + 3, fill="#634b38", outline="#d8cbbd", width=1)

        # Deretan bintang
        total = data["total_bintang"]
        jarak = 36
        mulai_x = cx - (total - 1) * jarak / 2
        for i in range(total):
            isi = "#f5c542" if i < data["bintang"] else "#7b8087"
            self._gambar_bintang(c, mulai_x + i * jarak, 98, 13, 5.5, isi, "#26201a")

        # Teks isi panel
        c.create_text(
            cx, 126, text=data["session_line"],
            fill="#f4ece2", font=("Segoe UI", 9), width=368, justify="center",
        )
        c.create_text(
            cx, 145, text=data["pemenang_line"],
            fill="#dfd3c3", font=("Segoe UI", 9), width=368, justify="center",
        )

        if data["reward_line"] or data["rank_line"]:
            if data["reward_line"]:
                warna_reward = "#7ee887" if hasil == "menang" else "#ffd585"
                c.create_text(
                    cx, 173, text=data["reward_line"],
                    fill=warna_reward, font=("Segoe UI", 18, "bold"),
                )
            if data["rank_line"]:
                c.create_text(
                    cx, 203, text=data["rank_line"],
                    fill="#ffffff", font=("Segoe UI", 10, "bold"), width=368, justify="center",
                )
            c.create_text(
                cx, 236, text=data["pesan_bawah"],
                fill="#f0e7dc", font=("Segoe UI", 9), width=362, justify="center",
            )
        else:
            c.create_text(
                cx, 198, text=data["pesan_bawah"],
                fill="#ffffff", font=("Segoe UI", 10), width=360, justify="center",
            )

        # Banner judul (menimpa tepi atas papan kayu)
        if hasil == "menang":
            judul, w_utama, w_terang, w_bawah = "KAMU MENANG!", "#4cb848", "#74da70", "#2d7c2b"
        elif hasil == "kalah":
            judul, w_utama, w_terang, w_bawah = "KAMU KALAH!", "#d94b4b", "#f07272", "#8e2727"
        else:
            judul, w_utama, w_terang, w_bawah = "PERTANDINGAN SELESAI", "#4f6d9a", "#7898c8", "#2d4261"

        c.create_rectangle(90, 12, 384, 58, fill="#4d3118", outline="")
        c.create_rectangle(85, 10, 385, 54, fill=w_bawah, outline="#1c1714", width=2)
        c.create_rectangle(85, 4, 385, 46, fill=w_utama, outline="#1c1714", width=2)
        c.create_rectangle(89, 7, 381, 12, fill=w_terang, outline="")
        c.create_text(cx + 1, 27, text=judul, fill="#1c1714", font=("Segoe UI", 16, "bold"))
        c.create_text(cx, 25, text=judul, fill="#ffffff", font=("Segoe UI", 16, "bold"))

        # Tombol aksi di bagian bawah papan
        y_btn = 295
        if bisa_lanjut:
            c.create_window(102, y_btn, window=self.btn_lobby, width=108, height=36)
            c.create_window(224, y_btn, window=self.btn_lihat_peta, width=108, height=36)
            c.create_window(357, y_btn, window=self.btn_lanjut, width=130, height=36)
        else:
            c.create_window(160, y_btn, window=self.btn_lobby, width=130, height=36)
            c.create_window(310, y_btn, window=self.btn_lihat_peta, width=130, height=36)

    @staticmethod
    def _gambar_siku(canvas, x, y, dx, dy):
        p, t = 28, 11
        titik = (
            x, y,
            x + p * dx, y,
            x + p * dx, y + t * dy,
            x + t * dx, y + t * dy,
            x + t * dx, y + p * dy,
            x, y + p * dy,
        )
        canvas.create_polygon(*titik, fill="#8f959d", outline="#23262d", width=2)

    @staticmethod
    def _gambar_bintang(canvas, cx, cy, r_luar, r_dalam, fill, outline):
        titik = []
        for i in range(10):
            sudut = math.radians(-90 + i * 36)
            r = r_luar if i % 2 == 0 else r_dalam
            titik.extend((cx + r * math.cos(sudut), cy + r * math.sin(sudut)))
        canvas.create_polygon(*titik, fill=fill, outline=outline, width=2)
