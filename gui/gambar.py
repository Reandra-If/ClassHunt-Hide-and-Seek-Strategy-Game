"""Aset ilustrasi untuk antarmuka ClassHunt."""

import tkinter as tk
from pathlib import Path


DIREKTORI_ASET = Path(__file__).with_name("aset")


def muat_gambar(master, nama: str, skala: int = 1) -> tk.PhotoImage:
    gambar = tk.PhotoImage(master=master, file=str(DIREKTORI_ASET / f"{nama}.png"))
    return gambar.subsample(skala) if skala > 1 else gambar
