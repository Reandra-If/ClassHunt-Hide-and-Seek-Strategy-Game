"""Pop-up matchmaking: slot terisi satu per satu, loading singkat, lalu masuk pertandingan."""
import customtkinter as ctk

from gui import tema

JEDA_SLOT_MS = 500
JEDA_LOADING_MS = 30
LANGKAH_LOADING = 0.025


class PopupAntrean(ctk.CTkFrame):
    """Lapisan yang menutup seluruh jendela agar tombol di belakangnya tidak bisa diklik."""

    def __init__(self, master):
        super().__init__(master, fg_color=tema.BG, corner_radius=0)
        self._job = None
        self._selesai = None
        kartu = ctk.CTkFrame(self, corner_radius=18, border_width=1, border_color=tema.BORDER)
        kartu.place(relx=0.5, rely=0.5, anchor="center")
        self.judul = ctk.CTkLabel(kartu, text="", font=ctk.CTkFont(size=19, weight="bold"),
                                  text_color=tema.BRIGHT)
        self.judul.grid(row=0, column=0, padx=24, pady=(18, 10))
        self.slot_labels = []
        for i in range(6):
            label = ctk.CTkLabel(kartu, text="", width=420, height=40, corner_radius=12,
                                 fg_color=tema.PANEL_DEEP, font=ctk.CTkFont(size=14))
            label.grid(row=i + 1, column=0, padx=24, pady=3)
            self.slot_labels.append(label)
        self.status = ctk.CTkLabel(kartu, text="", text_color=tema.MUTED)
        self.status.grid(row=7, column=0, pady=(10, 4))
        self.progres = ctk.CTkProgressBar(kartu, width=420, height=6,
                                          fg_color=tema.PANEL_DEEP, progress_color=tema.ACCENT)
        self.progres.grid(row=8, column=0, padx=24, pady=(0, 18))

    def mulai(self, pemain_room: list[str], pemain_lain: list[str], on_selesai):
        """pemain_room sudah mengisi slot; pemain_lain muncul bergantian."""
        self.batalkan()
        self._selesai = on_selesai
        self.judul.configure(text="Mencari Pemain...")
        self.progres.set(0)
        for i, label in enumerate(self.slot_labels):
            if i < len(pemain_room):
                label.configure(text=pemain_room[i], text_color=tema.TEXT)
            else:
                label.configure(text="Kosong...", text_color=tema.FAINT)
        self.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.lift()
        self._isi(len(pemain_room), list(pemain_lain))

    def _isi(self, terisi: int, sisa: list[str]):
        self.status.configure(text=f"{terisi}/6 pemain")
        if sisa:
            def berikutnya():
                self.slot_labels[terisi].configure(text=sisa[0], text_color=tema.TEXT)
                self._isi(terisi + 1, sisa[1:])
            self._job = self.after(JEDA_SLOT_MS, berikutnya)
        else:
            self.judul.configure(text="Match ditemukan!")
            self.status.configure(text="6/6 pemain · memuat map...")
            self._job = self.after(JEDA_SLOT_MS, lambda: self._loading(0.0))

    def _loading(self, nilai: float):
        self.progres.set(min(nilai, 1.0))
        if nilai >= 1.0:
            self._job = None
            self.place_forget()
            self._selesai()
            return
        self._job = self.after(JEDA_LOADING_MS, lambda: self._loading(nilai + LANGKAH_LOADING))

    def batalkan(self):
        if self._job is not None:
            self.after_cancel(self._job)
            self._job = None
        self.place_forget()