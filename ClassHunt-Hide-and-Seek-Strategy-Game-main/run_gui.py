import sys
from data_awal import generate_pemain_json
from services.storage import PEMAIN_JSON


def main():
    try:
        import customtkinter  
    except ImportError:
        print(
            "Library 'customtkinter' belum terpasang.\n"
            "Jalankan: pip install customtkinter",
            file=sys.stderr,
        )
        raise SystemExit(1)

    if not PEMAIN_JSON.exists():
        generate_pemain_json()

    from gui.app import App

    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()