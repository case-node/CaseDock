import json
import os
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk

# Dark Cyan Cyberpunk Palette
BG_MAIN = "#080d14"
BG_PANEL = "#0e1724"
BG_INPUT = "#060a10"
CYAN = "#00f0ff"
CYAN_DIM = "#0099aa"
CYAN_HOVER = "#162a3d"
TEXT_MAIN = "#d8f8ff"
TEXT_MUTED = "#6b8b9e"
RED_ACCENT = "#ff3b5c"


def app_dir() -> Path:
    """Returns the folder where the .exe or .pyw actually lives."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


CONFIG_FILE = app_dir() / "dock_config.json"


def default_apps() -> list[dict[str, str]]:
    """Auto-populates your suite if the .exe files are in the same folder."""
    base = app_dir()
    return [
        {"name": "CASE CLEANER", "desc": "Temp, Cache & Thumbnail Cleaner", "path": str(base / "CaseCleaner.exe")},
        {"name": "CASE SORTER", "desc": "Downloads Auto-Organizer", "path": str(base / "CaseSorter.exe")},
        {"name": "CASE DASH", "desc": "Live System Monitor & Task Killer", "path": str(base / "CaseDash.exe")},
    ]


class DockApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("CASE DOCK")
        self.root.geometry("360x480")
        self.root.minsize(320, 380)
        self.root.configure(bg=BG_MAIN)

        self.topmost_var = tk.BooleanVar(value=False)
        self.apps: list[dict[str, str]] = self._load_config()

        self._setup_styles()
        self._build_ui()
        self._render_apps()

    def _load_config(self) -> list[dict[str, str]]:
        if CONFIG_FILE.exists():
            try:
                return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                pass
        apps = default_apps()
        self._save_config(apps)
        return apps

    def _save_config(self, apps: list[dict[str, str]] | None = None):
        data = apps if apps is not None else self.apps
        try:
            CONFIG_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
        except OSError as e:
            messagebox.showerror("Save Error", f"Could not save config:\n{e}")

    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background=BG_MAIN)
        style.configure(
            "Cyber.TCheckbutton",
            background=BG_MAIN,
            foreground=TEXT_MAIN,
            font=("Consolas", 8),
            indicatorcolor=BG_INPUT,
            indicatorrelief=tk.FLAT,
        )
        style.map(
            "Cyber.TCheckbutton",
            background=[("active", BG_MAIN)],
            foreground=[("active", CYAN)],
            indicatorcolor=[("selected", CYAN)],
        )
        style.configure(
            "Small.TButton",
            background=BG_PANEL,
            foreground=CYAN,
            bordercolor=CYAN_DIM,
            borderwidth=1,
            font=("Consolas", 8, "bold"),
            padding=(8, 4),
        )
        style.map(
            "Small.TButton",
            background=[("active", CYAN_HOVER)],
            foreground=[("active", "#ffffff")],
        )

    def _build_ui(self):
        main = ttk.Frame(self.root, padding=12)
        main.pack(fill=tk.BOTH, expand=True)

        # Header
        header = ttk.Frame(main)
        header.pack(fill=tk.X, pady=(0, 10))

        tk.Label(
            header,
            text="CASE DOCK // SUITE",
            bg=BG_MAIN,
            fg=CYAN,
            font=("Consolas", 12, "bold"),
        ).pack(side=tk.LEFT)

        ttk.Checkbutton(
            header,
            text="Pin",
            variable=self.topmost_var,
            style="Cyber.TCheckbutton",
            command=lambda: self.root.attributes("-topmost", self.topmost_var.get()),
        ).pack(side=tk.RIGHT)

        # Scrollable / container area for app cards
        self.cards_frame = ttk.Frame(main)
        self.cards_frame.pack(fill=tk.BOTH, expand=True)

        # Footer controls
        footer = ttk.Frame(main)
        footer.pack(fill=tk.X, pady=(10, 0))

        ttk.Button(footer, text="+ Add Tool", style="Small.TButton", command=self.add_tool).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4)
        )
        ttk.Button(footer, text="Open Folder", style="Small.TButton", command=self.open_suite_folder).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 0)
        )

    def _render_apps(self):
        for widget in self.cards_frame.winfo_children():
            widget.destroy()

        if not self.apps:
            tk.Label(
                self.cards_frame,
                text="No tools added yet.\nClick '+ Add Tool' below.",
                bg=BG_MAIN,
                fg=TEXT_MUTED,
                font=("Consolas", 9),
            ).pack(pady=40)
            return

        for idx, item in enumerate(self.apps):
            card = tk.Frame(
                self.cards_frame,
                bg=BG_PANEL,
                highlightbackground=CYAN_DIM,
                highlightthickness=1,
                padx=10,
                pady=8,
            )
            card.pack(fill=tk.X, pady=5)

            # Left: Name + Description
            info = tk.Frame(card, bg=BG_PANEL)
            info.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

            exists = Path(item["path"]).exists()
            title_color = CYAN if exists else TEXT_MUTED

            tk.Label(
                info,
                text=item["name"],
                bg=BG_PANEL,
                fg=title_color,
                font=("Consolas", 10, "bold"),
                anchor="w",
            ).pack(fill=tk.X)

            subtext = item.get("desc", "") if exists else f"Missing: {Path(item['path']).name}"
            tk.Label(
                info,
                text=subtext,
                bg=BG_PANEL,
                fg=TEXT_MUTED,
                font=("Segoe UI", 8),
                anchor="w",
            ).pack(fill=tk.X)

            # Right: Launch & Remove buttons
            actions = tk.Frame(card, bg=BG_PANEL)
            actions.pack(side=tk.RIGHT, padx=(8, 0))

            launch_btn = tk.Button(
                actions,
                text="LAUNCH",
                bg=BG_INPUT,
                fg=CYAN,
                activebackground=CYAN_HOVER,
                activeforeground="#ffffff",
                relief=tk.FLAT,
                font=("Consolas", 8, "bold"),
                padx=10,
                pady=4,
                cursor="hand2",
                command=lambda p=item["path"]: self.launch_app(p),
            )
            launch_btn.pack(side=tk.LEFT, padx=(0, 4))

            del_btn = tk.Button(
                actions,
                text="X",
                bg=BG_INPUT,
                fg=TEXT_MUTED,
                activebackground=RED_ACCENT,
                activeforeground="#ffffff",
                relief=tk.FLAT,
                font=("Consolas", 8, "bold"),
                padx=6,
                pady=4,
                cursor="hand2",
                command=lambda i=idx: self.remove_tool(i),
            )
            del_btn.pack(side=tk.LEFT)

    def launch_app(self, path_str: str):
        target = Path(path_str)
        if not target.exists():
            # Let the user locate the missing .exe on the spot
            if messagebox.askyesno(
                "File Not Found",
                f"Could not find:\n{target}\n\nWould you like to browse for it?",
            ):
                new_path = filedialog.askopenfilename(
                    title="Locate Utility",
                    filetypes=[("Executables & Scripts", "*.exe *.pyw *.py *.bat"), ("All Files", "*.*")],
                )
                if new_path:
                    for item in self.apps:
                        if item["path"] == path_str:
                            item["path"] = new_path
                    self._save_config()
                    self._render_apps()
                    os.startfile(new_path)
            return

        try:
            # os.startfile handles UAC elevation prompts cleanly on Windows
            os.startfile(str(target))
        except OSError as e:
            messagebox.showerror("Launch Error", f"Could not launch {target.name}:\n{e}")

    def add_tool(self):
        filepath = filedialog.askopenfilename(
            title="Select Utility to Add",
            initialdir=str(app_dir()),
            filetypes=[("Executables & Scripts", "*.exe *.pyw *.py *.bat"), ("All Files", "*.*")],
        )
        if not filepath:
            return

        default_name = Path(filepath).stem.upper()
        name = simpledialog.askstring("Tool Name", "Display name:", initialvalue=default_name)
        if not name:
            return

        desc = simpledialog.askstring("Description", "Short description (optional):", initialvalue="Custom Utility")
        self.apps.append({"name": name.strip(), "desc": (desc or "").strip(), "path": filepath})
        self._save_config()
        self._render_apps()

    def remove_tool(self, index: int):
        name = self.apps[index]["name"]
        if messagebox.askyesno("Remove Tool", f"Remove '{name}' from the dock?"):
            self.apps.pop(index)
            self._save_config()
            self._render_apps()

    def open_suite_folder(self):
        os.startfile(str(app_dir()))


if __name__ == "__main__":
    root = tk.Tk()
    app = DockApp(root)
    root.mainloop()
