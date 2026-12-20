import customtkinter as ctk

from gui import tema


class TombolMusik(ctk.CTkButton):
    """Tombol hidup/mati musik latar; teksnya ikut berubah bila musik diubah dari tempat lain (tombol M)."""

    def __init__(self, master, musik, **opsi):
        gaya = dict(
            width=118, height=34, corner_radius=17, fg_color="transparent", border_width=1,
            border_color=tema.BORDER, text_color=tema.MUTED, hover_color=tema.HOVER_PANEL,
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        gaya.update(opsi)
        super().__init__(master, command=self._klik, **gaya)
        self.musik = musik
        musik.tambah_pendengar(self._segarkan)
        self._segarkan()

    def _klik(self):
        self.musik.toggle()

    def _segarkan(self):
        if not self.musik.tersedia:
            self.configure(text="Musik: tidak ada", state="disabled")
        elif self.musik.aktif:
            self.configure(text="Musik: Hidup", text_color=tema.ACCENT, state="normal")
        else:
            self.configure(text="Musik: Mati", text_color=tema.MUTED, state="normal")

    def destroy(self):
        self.musik.hapus_pendengar(self._segarkan)
        super().destroy()
