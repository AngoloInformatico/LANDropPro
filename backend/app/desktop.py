"""Console desktop compatta per controllare il server LANDrop Pro."""

from __future__ import annotations

import ctypes
from pathlib import Path
import socket
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import webbrowser

from PIL import Image, ImageTk
import uvicorn

try:
    import pystray
except ImportError:  # L'app resta utilizzabile anche senza il supporto tray opzionale.
    pystray = None

from app.core.config import save_preferences, settings
from app.services.network import local_addresses
from app.services.transfers import manager


COLORS = {
    "bg": "#090d18",
    "surface": "#11182a",
    "surface_alt": "#18223a",
    "border": "#2a3859",
    "text": "#f7f8ff",
    "muted": "#98a5bf",
    "primary": "#6d5dfc",
    "primary_hover": "#8073ff",
    "success": "#2dd4a0",
    "danger": "#ff5576",
    "warning": "#ffbd4a",
}


def _asset_path(filename: str) -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / "app-assets" / filename
    return Path(__file__).resolve().parent / "assets" / filename


def _set_windows_app_id() -> None:
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "AlexLignola.LANDropPro.1.0.1"
            )
        except (AttributeError, OSError):
            pass


class DesktopConsole:
    """Piccola finestra Start/Stop con stato, indirizzo e system tray."""

    def __init__(self, fastapi_app) -> None:
        _set_windows_app_id()
        self.fastapi_app = fastapi_app
        self.server: uvicorn.Server | None = None
        self.server_thread: threading.Thread | None = None
        self.tray_icon = None
        self.app_icon_photo: ImageTk.PhotoImage | None = None
        self.header_icon_photo: ImageTk.PhotoImage | None = None
        self._exiting = False

        self.root = tk.Tk()
        self.root.title(f"LANDrop Pro {settings.version}")
        self.root.geometry("640x270")
        self.root.resizable(False, False)
        self.root.configure(bg=COLORS["bg"])
        self.root.protocol("WM_DELETE_WINDOW", self.minimize_to_tray)
        self.root.bind("<Unmap>", self._on_unmap)
        self.fastapi_app.state.directory_picker = self._choose_directory_from_web

        self.port_var = tk.StringVar(value=str(settings.port))
        self.destination_var = tk.StringVar(value=str(manager.destination))
        self.status_var = tk.StringVar(value="Server arrestato")
        self.url_var = tk.StringVar(value=f"http://127.0.0.1:{settings.port}")
        self.auto_open_var = tk.BooleanVar(value=True)

        self._configure_window_icon()
        self._configure_style()
        self._build_interface()
        self._center_window()
        self._start_tray()

    def _center_window(self) -> None:
        """Posiziona la console al centro dell'area visibile dello schermo."""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        border = max(0, self.root.winfo_rootx() - self.root.winfo_x())
        titlebar = max(0, self.root.winfo_rooty() - self.root.winfo_y())
        outer_width = width + (border * 2)
        outer_height = height + titlebar + border
        x = max(0, (self.root.winfo_screenwidth() - outer_width) // 2)
        y = max(0, (self.root.winfo_screenheight() - outer_height) // 2)
        self.root.geometry(f"{width}x{height}+{x}+{y}")

    def _configure_window_icon(self) -> None:
        ico_path = _asset_path("landrop-pro.ico")
        png_path = _asset_path("landrop-pro.png")
        try:
            self.root.iconbitmap(default=str(ico_path))
        except tk.TclError:
            pass
        try:
            image = Image.open(png_path).convert("RGBA")
            self.app_icon_photo = ImageTk.PhotoImage(image.resize((64, 64), Image.Resampling.LANCZOS))
            self.root.iconphoto(True, self.app_icon_photo)
            self.header_icon_photo = ImageTk.PhotoImage(image.resize((46, 46), Image.Resampling.LANCZOS))
        except (OSError, tk.TclError):
            self.header_icon_photo = None

    def _configure_style(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("TFrame", background=COLORS["bg"])
        style.configure("Surface.TFrame", background=COLORS["surface"])
        style.configure("TLabel", background=COLORS["bg"], foreground=COLORS["text"], font=("Segoe UI", 10))
        style.configure("Muted.TLabel", foreground=COLORS["muted"], font=("Segoe UI", 9))
        style.configure("Title.TLabel", foreground=COLORS["text"], font=("Segoe UI Semibold", 20))
        style.configure(
            "TEntry",
            fieldbackground=COLORS["surface_alt"],
            foreground=COLORS["text"],
            bordercolor=COLORS["border"],
            insertcolor=COLORS["text"],
            padding=8,
        )
        style.configure("TCheckbutton", background=COLORS["surface"], foreground=COLORS["muted"])
        style.map("TCheckbutton", background=[("active", COLORS["surface"])])
        self._button_style(style, "Primary.TButton", COLORS["primary"], COLORS["primary_hover"])
        self._button_style(style, "Danger.TButton", COLORS["danger"], "#ff6f8b")
        self._button_style(style, "Secondary.TButton", COLORS["surface_alt"], COLORS["border"])

    @staticmethod
    def _button_style(style: ttk.Style, name: str, color: str, active: str) -> None:
        style.configure(
            name,
            background=color,
            foreground="#ffffff",
            borderwidth=0,
            padding=(14, 9),
            font=("Segoe UI Semibold", 9),
        )
        style.map(
            name,
            background=[("active", active), ("disabled", COLORS["border"])],
            foreground=[("disabled", COLORS["muted"])],
        )

    def _build_interface(self) -> None:
        outer = ttk.Frame(self.root, padding=(20, 16))
        outer.pack(fill="both", expand=True)

        heading = ttk.Frame(outer)
        heading.pack(fill="x", pady=(0, 12))
        if self.header_icon_photo:
            tk.Label(
                heading,
                image=self.header_icon_photo,
                bg=COLORS["bg"],
                bd=0,
            ).pack(side="left", padx=(0, 11))
        title_box = ttk.Frame(heading)
        title_box.pack(side="left")
        ttk.Label(title_box, text="LANDrop Pro", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            title_box,
            text=f"Server locale · versione {settings.version}",
            style="Muted.TLabel",
        ).pack(anchor="w")
        ttk.Button(
            heading,
            text="Impostazioni",
            style="Secondary.TButton",
            command=self.open_settings,
        ).pack(side="right")

        card = ttk.Frame(outer, style="Surface.TFrame", padding=(16, 14))
        card.pack(fill="x")

        status_row = ttk.Frame(card, style="Surface.TFrame")
        status_row.pack(fill="x", pady=(0, 10))
        self.led = tk.Canvas(status_row, width=16, height=16, bg=COLORS["surface"], highlightthickness=0)
        self.led.pack(side="left", padx=(0, 8))
        self.led_dot = self.led.create_oval(2, 2, 14, 14, fill=COLORS["danger"], outline="")
        self.status_label = tk.Label(
            status_row,
            textvariable=self.status_var,
            bg=COLORS["surface"],
            fg=COLORS["danger"],
            font=("Segoe UI Semibold", 10),
        )
        self.status_label.pack(side="left")
        self.stop_button = ttk.Button(
            status_row,
            text="Stop",
            style="Danger.TButton",
            command=self.stop_server,
            state="disabled",
        )
        self.stop_button.pack(side="right")
        self.start_button = ttk.Button(
            status_row,
            text="Start",
            style="Primary.TButton",
            command=self.start_server,
        )
        self.start_button.pack(side="right", padx=(0, 7))

        actions = ttk.Frame(card, style="Surface.TFrame")
        actions.pack(fill="x")
        ttk.Entry(actions, textvariable=self.url_var, state="readonly", width=37).pack(
            side="left", fill="x", expand=True
        )
        ttk.Button(actions, text="Copia", style="Secondary.TButton", command=self.copy_url).pack(
            side="left", padx=(8, 0)
        )
        ttk.Button(actions, text="Apri", style="Secondary.TButton", command=self.open_browser).pack(
            side="left", padx=(6, 0)
        )
        ttk.Label(
            outer,
            text="Porta libera automatica · Chiudi o minimizza per usare l'icona tray",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(10, 0))

    def open_settings(self) -> None:
        dialog = tk.Toplevel(self.root)
        dialog.title("Impostazioni LANDrop Pro")
        dialog.geometry("560x250")
        dialog.resizable(False, False)
        dialog.configure(bg=COLORS["bg"])
        dialog.transient(self.root)
        dialog.grab_set()
        if self.app_icon_photo:
            dialog.iconphoto(True, self.app_icon_photo)

        panel = ttk.Frame(dialog, style="Surface.TFrame", padding=20)
        panel.pack(fill="both", expand=True, padx=16, pady=16)
        ttk.Label(panel, text="Porta HTTP", style="Muted.TLabel", background=COLORS["surface"]).pack(anchor="w")
        ttk.Entry(panel, textvariable=self.port_var).pack(fill="x", pady=(5, 12))
        ttk.Label(panel, text="Cartella di destinazione", style="Muted.TLabel", background=COLORS["surface"]).pack(anchor="w")
        destination_row = ttk.Frame(panel, style="Surface.TFrame")
        destination_row.pack(fill="x", pady=(5, 10))
        ttk.Entry(destination_row, textvariable=self.destination_var).pack(side="left", fill="x", expand=True)
        ttk.Button(destination_row, text="Scegli…", style="Secondary.TButton", command=self.choose_destination).pack(side="left", padx=(8, 0))
        ttk.Checkbutton(
            panel,
            text="Apri il browser automaticamente dopo Start",
            variable=self.auto_open_var,
        ).pack(side="left")
        ttk.Button(
            panel,
            text="Salva",
            style="Primary.TButton",
            command=lambda: self._save_settings(dialog),
        ).pack(side="right")

    def _save_settings(self, dialog: tk.Toplevel) -> None:
        try:
            port = int(self.port_var.get())
            if not 1 <= port <= 65535:
                raise ValueError
        except ValueError:
            messagebox.showerror("Porta non valida", "Inserisci una porta compresa tra 1 e 65535.", parent=dialog)
            return
        try:
            destination = manager.set_destination(Path(self.destination_var.get()))
        except OSError as exc:
            messagebox.showerror("Cartella non disponibile", str(exc), parent=dialog)
            return
        settings.port = port
        settings.destination = destination
        save_preferences()
        if not self.server_thread or not self.server_thread.is_alive():
            self.url_var.set(f"http://127.0.0.1:{port}")
        dialog.destroy()

    def start_server(self) -> None:
        if self.server_thread and self.server_thread.is_alive():
            return
        try:
            preferred_port = int(self.port_var.get())
            if not 1 <= preferred_port <= 65535:
                raise ValueError
        except ValueError:
            messagebox.showerror("Porta non valida", "Inserisci una porta compresa tra 1 e 65535.")
            return
        try:
            port = self._find_available_port(preferred_port)
            destination = manager.set_destination(Path(self.destination_var.get()))
        except (OSError, RuntimeError) as exc:
            messagebox.showerror("Server non disponibile", str(exc))
            return

        settings.port = port
        settings.destination = destination
        save_preferences()
        self.port_var.set(str(port))
        config = uvicorn.Config(
            self.fastapi_app,
            host=settings.host,
            port=port,
            log_level="warning",
            log_config=None,
        )
        self.server = uvicorn.Server(config)
        self.server_thread = threading.Thread(
            target=self.server.run,
            name="LANDrop-Uvicorn",
            daemon=True,
        )
        self.server_thread.start()
        suffix = f" · porta {preferred_port} occupata, uso {port}" if port != preferred_port else ""
        self._set_status(f"Avvio in corso{suffix}", COLORS["warning"])
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self.root.after(450, self._confirm_started)

    def _confirm_started(self) -> None:
        if not self.server_thread or not self.server_thread.is_alive():
            self._set_stopped("Avvio non riuscito")
            return
        addresses = local_addresses(settings.port)
        url = addresses[0].url if addresses else f"http://127.0.0.1:{settings.port}"
        self.url_var.set(url)
        self._set_status("Server attivo", COLORS["success"])
        if self.auto_open_var.get():
            webbrowser.open(url)

    def stop_server(self) -> None:
        if self.server:
            self._set_status("Arresto in corso", COLORS["warning"])
            self.server.should_exit = True
            self.root.after(120, self._wait_for_stop)
        else:
            self._set_stopped()

    def _wait_for_stop(self) -> None:
        if self.server_thread and self.server_thread.is_alive():
            self.root.after(120, self._wait_for_stop)
            return
        self._set_stopped()

    def _set_stopped(self, message: str = "Server arrestato") -> None:
        self.server = None
        self.server_thread = None
        self._set_status(message, COLORS["danger"])
        self.start_button.configure(state="normal")
        self.stop_button.configure(state="disabled")

    def _set_status(self, message: str, color: str) -> None:
        self.status_var.set(message)
        self.status_label.configure(fg=color)
        self.led.itemconfigure(self.led_dot, fill=color)

    def choose_destination(self) -> None:
        selected = filedialog.askdirectory(
            parent=self.root,
            title="Scegli cartella destinazione",
            initialdir=self.destination_var.get(),
        )
        if selected:
            self.destination_var.set(selected)

    def _choose_directory_from_web(self, title: str, initial_directory: str) -> str:
        """Esegue il dialogo nel thread Tk e lo porta davanti al browser."""
        completed = threading.Event()
        result: dict[str, str | Exception] = {}

        def show_dialog() -> None:
            try:
                self.restore_window()
                self.root.attributes("-topmost", True)
                self.root.update()
                result["path"] = filedialog.askdirectory(
                    parent=self.root,
                    title=title,
                    initialdir=initial_directory,
                )
            except Exception as exc:  # Propagata al thread FastAPI.
                result["error"] = exc
            finally:
                try:
                    self.root.attributes("-topmost", False)
                except tk.TclError:
                    pass
                completed.set()

        self.root.after(0, show_dialog)
        if not completed.wait(timeout=1800):
            raise TimeoutError("Il selettore cartella non ha risposto")
        if "error" in result:
            raise result["error"]
        return str(result.get("path", ""))

    def copy_url(self) -> None:
        self.root.clipboard_clear()
        self.root.clipboard_append(self.url_var.get())

    def open_browser(self) -> None:
        if self.server_thread and self.server_thread.is_alive():
            webbrowser.open(self.url_var.get())
        else:
            messagebox.showinfo("Server non attivo", "Premi Start per avviare il server.")

    @staticmethod
    def _port_available(port: int) -> bool:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                probe.bind(("0.0.0.0", port))
            except OSError:
                return False
        return True

    @classmethod
    def _find_available_port(cls, preferred: int, attempts: int = 100) -> int:
        last_port = min(65535, preferred + attempts - 1)
        for port in range(preferred, last_port + 1):
            if cls._port_available(port):
                return port
        raise RuntimeError(
            f"Nessuna porta libera tra {preferred} e {last_port}. Modifica la porta nelle impostazioni."
        )

    def _start_tray(self) -> None:
        if pystray is None:
            return
        try:
            image = Image.open(_asset_path("landrop-pro.png")).convert("RGBA")
            menu = pystray.Menu(
                pystray.MenuItem("Mostra LANDrop Pro", self._tray_show, default=True),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("Avvia server", self._tray_start),
                pystray.MenuItem("Arresta server", self._tray_stop),
                pystray.MenuItem("Esci", self._tray_exit),
            )
            self.tray_icon = pystray.Icon("LANDropPro", image, "LANDrop Pro", menu)
            self.tray_icon.run_detached()
        except OSError:
            self.tray_icon = None

    def _tray_show(self, _icon=None, _item=None) -> None:
        self.root.after(0, self.restore_window)

    def _tray_start(self, _icon=None, _item=None) -> None:
        self.root.after(0, self.start_server)

    def _tray_stop(self, _icon=None, _item=None) -> None:
        self.root.after(0, self.stop_server)

    def _tray_exit(self, _icon=None, _item=None) -> None:
        self.root.after(0, self.exit_application)

    def _on_unmap(self, event) -> None:
        if event.widget is self.root:
            self.root.after(80, self._hide_if_iconic)

    def _hide_if_iconic(self) -> None:
        if not self._exiting and self.root.state() == "iconic" and self.tray_icon:
            self.root.withdraw()

    def minimize_to_tray(self) -> None:
        if self.tray_icon:
            self.root.withdraw()
        else:
            self.root.iconify()

    def restore_window(self) -> None:
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def exit_application(self) -> None:
        self._exiting = True
        if self.server:
            self.server.should_exit = True
        if self.tray_icon:
            self.tray_icon.stop()
            self.tray_icon = None
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()


def run_desktop(fastapi_app) -> None:
    """Avvia la console grafica del server."""
    DesktopConsole(fastapi_app).run()
