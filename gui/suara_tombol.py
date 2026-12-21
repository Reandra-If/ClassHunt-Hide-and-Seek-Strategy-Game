"""Bunyi klik untuk semua tombol, checkbox, dan teks tautan, termasuk yang ada di dialog."""
import customtkinter as ctk


def _bisa_diklik(widget) -> bool:
    # klik mendarat di canvas/label bagian dalam, jadi telusuri induknya sampai ketemu widget CTk
    while widget is not None and not isinstance(widget, str):
        if isinstance(widget, (ctk.CTkButton, ctk.CTkCheckBox)):
            return widget.cget("state") != "disabled"
        if isinstance(widget, ctk.CTkLabel):
            try:
                if str(widget.cget("cursor")) == "hand2":
                    return True
            except ValueError:
                pass
        widget = widget.master
    return False


def pasang_suara_tombol(app, musik):
    """Satu pengikat untuk seluruh aplikasi, jadi tombol baru otomatis ikut berbunyi."""
    def saat_tekan(event):
        if _bisa_diklik(event.widget):
            musik.klik()

    app.bind_all("<ButtonPress-1>", saat_tekan, add="+")
