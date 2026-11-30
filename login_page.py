import customtkinter as ctk


class LoginPage(ctk.CTkFrame):

    DEFAULT_BORDER = ("#979DA2", "#565B5E")
    ERROR_BORDER = "#E74C3C"

    def __init__(self, master, on_login, get_sample_nicknames):
        super().__init__(master, fg_color="transparent")
        self.on_login = on_login
        self.get_sample_nicknames = get_sample_nicknames

        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(2, weight=1)

        card = ctk.CTkFrame(self, corner_radius=14, border_width=1)
        card.grid(row=1, column=1, padx=24, pady=24, sticky="nsew")
        card.grid_columnconfigure(0, weight=1)

        title_lbl = ctk.CTkLabel(
            card,
            text="HIDE AND SEEK",
            font=ctk.CTkFont(size=26, weight="bold"),
        )
        title_lbl.grid(row=0, column=0, padx=36, pady=(28, 4))

        subtitle_lbl = ctk.CTkLabel(
            card,
            text="Masuk menggunakan nickname yang terdaftar di pemain.json",
            font=ctk.CTkFont(size=13),
            text_color=("gray35", "gray70"),
        )
        subtitle_lbl.grid(row=1, column=0, padx=36, pady=(0, 18))

        nick_lbl = ctk.CTkLabel(
            card,
            text="Nickname Pemain",
            font=ctk.CTkFont(size=13, weight="bold"),
            anchor="w",
        )
        nick_lbl.grid(row=2, column=0, padx=36, pady=(0, 6), sticky="w")

        self.nickname_entry = ctk.CTkEntry(
            card,
            placeholder_text="Contoh: Putri, Reandra, Nabil...",
            width=320,
            height=38,
            border_width=2,
            border_color=self.DEFAULT_BORDER,
        )
        self.nickname_entry.grid(row=3, column=0, padx=36, pady=(0, 6), sticky="ew")
        self.nickname_entry.bind("<Return>", self._handle_submit)

        self.error_label = ctk.CTkLabel(
            card,
            text="",
            font=ctk.CTkFont(size=12),
            text_color=self.ERROR_BORDER,
            anchor="w",
            wraplength=320,
        )
        self.error_label.grid(row=4, column=0, padx=36, pady=(0, 12), sticky="w")

        self.login_btn = ctk.CTkButton(
            card,
            text="Masuk ke Lobby",
            height=38,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self._handle_submit,
        )
        self.login_btn.grid(row=5, column=0, padx=36, pady=(0, 16), sticky="ew")

        self.sample_label = ctk.CTkLabel(
            card,
            text="",
            font=ctk.CTkFont(size=11),
            text_color=("gray40", "gray65"),
            wraplength=320,
            justify="center",
        )
        self.sample_label.grid(row=6, column=0, padx=36, pady=(0, 24))

    def on_show(self):
        self.nickname_entry.delete(0, "end")
        self.nickname_entry.configure(border_color=self.DEFAULT_BORDER)
        self.error_label.configure(text="")
        samples = self.get_sample_nicknames()
        if samples:
            self.sample_label.configure(text="Akun terdaftar: " + ", ".join(samples))
        self.nickname_entry.focus_set()

    def _handle_submit(self, event=None):
        nickname = self.nickname_entry.get().strip()
        ok, message = self.on_login(nickname)
        if not ok:
            self.nickname_entry.configure(border_color=self.ERROR_BORDER)
            self.error_label.configure(text=message)
        else:
            self.nickname_entry.configure(border_color=self.DEFAULT_BORDER)
            self.error_label.configure(text="")