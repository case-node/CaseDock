"""
CASE DOCK v2.0 — Cyber Ops Command Launcher
Upgraded with netrecon-styled neon tool cards, live running-process detection,
search & category filters, dark tool editor modal (args, workdir, UAC elevation),
reordering, mini system telemetry, and auto-discovery of CASEware & netrecon.
"""

from __future__ import annotations

import ctypes
import json
import os
import shlex
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Optional

_CODE_DIR = Path(__file__).resolve().parent
if str(_CODE_DIR) not in sys.path:
    sys.path.insert(0, str(_CODE_DIR))

import case_theme as ct

try:
    import psutil
except ImportError:
    psutil = None  # type: ignore[assignment]


CONFIG_FILE = ct.suite_dir() / "dock_config.json"


def _preferred_tool_path(exe_name: str, bat_name: str, pyw_name: str) -> str:
    root = ct.suite_dir()
    for candidate in (root / exe_name, root / bat_name, root / "Code" / pyw_name):
        if candidate.exists():
            return str(candidate)
    return str(root / exe_name)


def default_apps() -> list[dict]:
    apps = [
        {
            "name": "CASE CLEANER",
            "desc": "Multi-profile cache, temp & custom folder sanitizer",
            "path": _preferred_tool_path("CaseCleaner.exe", "Launch-CaseCleaner.bat", "cleaner_gui.pyw"),
            "category": "CASEware",
            "args": "",
            "workdir": "",
            "admin": False,
        },
        {
            "name": "CASE SORTER",
            "desc": "Smart file organizer with preview, rules & Undo",
            "path": _preferred_tool_path("CaseSorter.exe", "Launch-CaseSorter.bat", "sorter_gui.pyw"),
            "category": "CASEware",
            "args": "",
            "workdir": "",
            "admin": False,
        },
        {
            "name": "CASE DASH",
            "desc": "Live telemetry sparklines, process inspector & network view",
            "path": _preferred_tool_path("CaseDash.exe", "Launch-CaseDash.bat", "dashboard_gui.pyw"),
            "category": "CASEware",
            "args": "",
            "workdir": "",
            "admin": False,
        },
    ]
    netrecon_bat = Path("E:/netrecon/start-netrecon-web.bat")
    if netrecon_bat.exists():
        apps.append(
            {
                "name": "NETRECON WEB",
                "desc": "Local network reconnaissance dashboard (port 8080)",
                "path": str(netrecon_bat),
                "category": "Network",
                "args": "",
                "workdir": str(netrecon_bat.parent),
                "admin": False,
            }
        )
    return apps


def normalize_entry(raw: dict) -> dict:
    name = str(raw.get("name", "UNTITLED")).strip() or "UNTITLED"
    path = str(raw.get("path", "")).strip()
    cat = str(raw.get("category", "")).strip()
    if not cat:
        if name.upper().startswith("CASE "):
            cat = "CASEware"
        elif "netrecon" in name.lower() or "netrecon" in path.lower():
            cat = "Network"
        else:
            cat = "External"
    return {
        "name": name,
        "desc": str(raw.get("desc", "")).strip(),
        "path": path,
        "category": cat,
        "args": str(raw.get("args", "")).strip(),
        "workdir": str(raw.get("workdir", "")).strip(),
        "admin": bool(raw.get("admin", False)),
    }


def _find_pythonw() -> str:
    exe = Path(sys.executable)
    if exe.name.lower() == "python.exe":
        pw = exe.with_name("pythonw.exe")
        if pw.exists():
            return str(pw)
    return str(exe)


# ---------------------------------------------------------------------------
# Dark Cyber Tool Editor Dialog
# ---------------------------------------------------------------------------


class ToolEditorDialog(tk.Toplevel):
    def __init__(self, parent: tk.Tk, title: str, initial: Optional[dict] = None):
        super().__init__(parent)
        self.result: Optional[dict] = None
        ct.apply_window_chrome(self, title, icon_name="dock.ico", geometry="500x430", minsize=(460, 410))
        self.transient(parent)
        self.grab_set()

        data = normalize_entry(initial or {"name": "", "desc": "", "path": "", "category": "External"})

        frame = tk.Frame(self, bg=ct.BG_ELEV, highlightbackground=ct.BLUE, highlightthickness=1, padx=16, pady=14)
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        def _field(label: str, var: tk.StringVar, browse_cb=None) -> tk.Entry:
            tk.Label(frame, text=label.upper(), bg=ct.BG_ELEV, fg=ct.PURPLE_LIGHT, font=ct.mono_font(self, 7, bold=True)).pack(anchor="w")
            row = tk.Frame(frame, bg=ct.BG_ELEV)
            row.pack(fill=tk.X, pady=(3, 10))
            ent = tk.Entry(
                row,
                textvariable=var,
                bg=ct.INPUT_BG,
                fg=ct.TEXT,
                insertbackground=ct.BLUE,
                relief=tk.FLAT,
                font=ct.mono_font(self, 9),
                highlightbackground=ct.BORDER,
                highlightthickness=1,
            )
            ent.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=4)
            if browse_cb:
                ct.CyberButton(row, text="BROWSE", variant="default", command=browse_cb, padx=8, pady=3, font_size=7).pack(side=tk.RIGHT, padx=(6, 0))
            return ent

        self.name_var = tk.StringVar(value=data["name"])
        self.desc_var = tk.StringVar(value=data["desc"])
        self.path_var = tk.StringVar(value=data["path"])
        self.args_var = tk.StringVar(value=data["args"])
        self.work_var = tk.StringVar(value=data["workdir"])
        self.cat_var = tk.StringVar(value=data["category"])
        self.admin_var = tk.BooleanVar(value=data["admin"])

        e_name = _field("Display Name", self.name_var)
        _field("Description", self.desc_var)
        _field("Target Executable / Script / URL", self.path_var, browse_cb=self._browse_path)
        _field("Arguments (Optional)", self.args_var)
        _field("Working Directory (Optional)", self.work_var, browse_cb=self._browse_dir)

        bottom_row = tk.Frame(frame, bg=ct.BG_ELEV)
        bottom_row.pack(fill=tk.X, pady=(0, 12))

        tk.Label(bottom_row, text="CATEGORY:", bg=ct.BG_ELEV, fg=ct.PURPLE_LIGHT, font=ct.mono_font(self, 7, bold=True)).pack(side=tk.LEFT, padx=(0, 6))
        cat_cb = ttk.Combobox(
            bottom_row,
            textvariable=self.cat_var,
            values=["CASEware", "Network", "System", "External"],
            style="Cyber.TCombobox",
            width=13,
            font=ct.mono_font(self, 8),
        )
        cat_cb.pack(side=tk.LEFT, padx=(0, 14))

        style = ttk.Style(self)
        style.configure("Dlg.TCheckbutton", background=ct.BG_ELEV, foreground=ct.TEXT_SOFT, font=ct.sans_font(self, 9), indicatorcolor=ct.INPUT_BG)
        style.map("Dlg.TCheckbutton", background=[("active", ct.BG_ELEV)], foreground=[("active", ct.BLUE)], indicatorcolor=[("selected", ct.BLUE)])
        ttk.Checkbutton(bottom_row, text="Run as Administrator (UAC)", variable=self.admin_var, style="Dlg.TCheckbutton").pack(side=tk.LEFT)

        btns = tk.Frame(frame, bg=ct.BG_ELEV)
        btns.pack(fill=tk.X)
        ct.CyberButton(btns, text="CANCEL", variant="ghost", command=self.destroy, padx=12, pady=5).pack(side=tk.RIGHT, padx=(6, 0))
        ct.CyberButton(btns, text="SAVE TOOL", variant="primary", command=self._save, padx=14, pady=5).pack(side=tk.RIGHT)

        e_name.focus_set()
        self.bind("<Escape>", lambda _e: self.destroy())

    def _browse_path(self) -> None:
        fp = filedialog.askopenfilename(
            parent=self,
            title="Select Tool Executable or Script",
            initialdir=str(ct.suite_dir()),
            filetypes=[("Executables & Scripts", "*.exe *.bat *.cmd *.pyw *.py *.lnk"), ("All Files", "*.*")],
        )
        if fp:
            self.path_var.set(fp)
            if not self.name_var.get().strip():
                self.name_var.set(Path(fp).stem.upper())

    def _browse_dir(self) -> None:
        d = filedialog.askdirectory(parent=self, title="Select Working Directory")
        if d:
            self.work_var.set(d)

    def _save(self) -> None:
        name = self.name_var.get().strip()
        path = self.path_var.get().strip()
        if not name or not path:
            messagebox.showwarning("Missing Fields", "Both Display Name and Target Path are required.", parent=self)
            return
        self.result = {
            "name": name,
            "desc": self.desc_var.get().strip(),
            "path": path,
            "category": self.cat_var.get().strip() or "External",
            "args": self.args_var.get().strip(),
            "workdir": self.work_var.get().strip(),
            "admin": bool(self.admin_var.get()),
        }
        self.destroy()


# ---------------------------------------------------------------------------
# Main Dock Application
# ---------------------------------------------------------------------------


class DockApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        ct.apply_window_chrome(
            root,
            title="CASE DOCK // COMMAND LAUNCHER",
            icon_name="dock.ico",
            geometry="660x680",
            minsize=(560, 540),
        )
        ct.setup_ttk_styles(root)

        self.hints = ct.HintManager(root)
        self.toast = ct.ToastManager(root)

        self._topmost = False
        self._active_filter = "all"
        self._search_var = tk.StringVar(value="")
        self._running_keys: set[str] = set()

        self.apps: list[dict] = self._load_config()

        self._build_ui()
        self._search_var.trace_add("write", lambda *_: self._render_cards())
        self._poll_status()

    def _load_config(self) -> list[dict]:
        if CONFIG_FILE.exists():
            try:
                raw = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
                if isinstance(raw, list):
                    return [normalize_entry(item) for item in raw if isinstance(item, dict)]
            except (json.JSONDecodeError, OSError):
                pass
        apps = default_apps()
        self._save_config(apps)
        return apps

    def _save_config(self, apps: Optional[list[dict]] = None) -> None:
        data = apps if apps is not None else self.apps
        try:
            CONFIG_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
        except OSError as e:
            messagebox.showerror("Save Error", f"Could not save config:\n{e}")

    def _build_ui(self) -> None:
        shell = tk.Frame(self.root, bg=ct.BG, padx=14, pady=12)
        shell.pack(fill=tk.BOTH, expand=True)

        # Header
        self.header = ct.CyberHeader(
            shell,
            eyebrow="CASEWARE // COMMAND DOCK",
            title="CASE DOCK",
            subtitle="Central launcher & status monitor for local utilities",
            emblem="dock",
            status_text="ONLINE",
            hints=self.hints,
        )
        self.header.pack(fill=tk.X, pady=(0, 12))

        self.pin_btn = ct.CyberButton(
            self.header.actions_frame,
            text="PIN: OFF",
            variant="default",
            command=self._toggle_pin,
            padx=9,
            pady=5,
            font_size=7,
        )
        self.pin_btn.pack(side=tk.LEFT, padx=(0, 6))
        self.hints.bind(self.pin_btn, "Pin Dock", "Keep CASE DOCK floating above other windows for rapid tool access.")

        btn_folder = ct.CyberButton(
            self.header.actions_frame,
            text="FOLDER",
            variant="ghost",
            command=lambda: ct.open_in_explorer(ct.suite_dir()),
            padx=9,
            pady=5,
            font_size=7,
        )
        btn_folder.pack(side=tk.LEFT)
        self.hints.bind(btn_folder, "Open Suite Folder", "Opens the root E:\\CASEware directory in Windows Explorer.")

        # Mini HUD Row (3 compact bracketed cards)
        hud = tk.Frame(shell, bg=ct.BG)
        hud.pack(fill=tk.X, pady=(0, 12))
        for i in range(3):
            hud.columnconfigure(i, weight=1, uniform="hud")

        self.card_tools = ct.HudCard(hud, "01", "Suite Tools", "0 / 0", "All paths verified", color="blue")
        self.card_tools.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        self.card_running = ct.HudCard(hud, "02", "Active Now", "0", "Live process detection", color="mint")
        self.card_running.grid(row=0, column=1, sticky="nsew", padx=(0, 8))

        self.card_sys = ct.HudCard(hud, "03", "System Load", "READY", "CPU / RAM monitor", color="purple")
        self.card_sys.grid(row=0, column=2, sticky="nsew")

        # Main Panel
        panel = tk.Frame(shell, bg=ct.SURFACE, highlightbackground=ct.BORDER, highlightthickness=1)
        panel.pack(fill=tk.BOTH, expand=True)

        # Search + Filter Chips
        ctrl = tk.Frame(panel, bg=ct.HEADER_BG, padx=12, pady=9)
        ctrl.pack(fill=tk.X)
        tk.Frame(panel, bg=ct.BORDER, height=1).pack(fill=tk.X)

        search = ct.CyberSearchBox(ctrl, self._search_var, placeholder="Search tools...")
        search.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))

        self.chips = ct.FilterChipBar(
            ctrl,
            chips=[
                ("all", "All"),
                ("CASEware", "CASEware"),
                ("Network", "Network"),
                ("External", "External"),
                ("running", "Running"),
            ],
            on_change=self._on_filter_change,
            bg=ct.HEADER_BG,
        )
        self.chips.pack(side=tk.LEFT)

        # Scrollable Canvas for Cards
        scroll_wrap = tk.Frame(panel, bg=ct.SURFACE)
        scroll_wrap.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self._canvas = tk.Canvas(scroll_wrap, bg=ct.SURFACE, highlightthickness=0, bd=0)
        vsb = ttk.Scrollbar(scroll_wrap, orient=tk.VERTICAL, command=self._canvas.yview, style="Cyber.Vertical.TScrollbar")
        self._canvas.configure(yscrollcommand=vsb.set)
        self._canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        self.cards_frame = tk.Frame(self._canvas, bg=ct.SURFACE)
        self._canvas_win = self._canvas.create_window((0, 0), window=self.cards_frame, anchor="nw")
        self.cards_frame.bind("<Configure>", lambda _e: self._canvas.configure(scrollregion=self._canvas.bbox("all")))
        self._canvas.bind("<Configure>", lambda e: self._canvas.itemconfigure(self._canvas_win, width=e.width))
        self._canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        # Footer Bar
        footer = tk.Frame(shell, bg=ct.BG, pady=10)
        footer.pack(fill=tk.X)

        btn_add = ct.CyberButton(footer, text="+ ADD TOOL", variant="primary", command=self.add_tool, padx=14, pady=6, font_size=8)
        btn_add.pack(side=tk.LEFT, padx=(0, 8))
        self.hints.bind(btn_add, "Add Custom Tool", "Add any .exe, .bat, .pyw script, or web URL to your CASE DOCK.")

        btn_detect = ct.CyberButton(footer, text="SYNC SUITE & NETRECON", variant="default", command=self.sync_known_tools, padx=11, pady=6, font_size=8)
        btn_detect.pack(side=tk.LEFT, padx=(0, 8))
        self.hints.bind(btn_detect, "Auto-Detect Tools", "Links CASE Cleaner/Sorter/Dash launchers (preferring latest scripts/launchers) and detects E:\\netrecon automatically.")

        btn_launch_all = ct.CyberButton(footer, text="LAUNCH SUITE", variant="ghost", command=self.launch_all_caseware, padx=11, pady=6, font_size=8)
        btn_launch_all.pack(side=tk.RIGHT)
        self.hints.bind(btn_launch_all, "Launch Core Suite", "Launches all CASEware utilities currently configured in the dock.")

    def _on_mousewheel(self, event: tk.Event) -> None:
        if self._canvas.winfo_exists():
            self._canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _toggle_pin(self) -> None:
        self._topmost = not self._topmost
        self.root.attributes("-topmost", self._topmost)
        self.pin_btn.set_text("PIN: ON" if self._topmost else "PIN: OFF")
        self.pin_btn.set_variant("active" if self._topmost else "default")

    def _on_filter_change(self, key: str) -> None:
        self._active_filter = key
        self._render_cards()

    # -----------------------------------------------------------------------
    # Process Running Detection & Telemetry
    # -----------------------------------------------------------------------

    def _detect_running_keys(self) -> set[str]:
        running: set[str] = set()
        if psutil is None:
            return running
        procs_info: list[tuple[str, str]] = []
        for p in psutil.process_iter(["name", "cmdline"]):
            try:
                nm = (p.info.get("name") or "").lower()
                cmd = " ".join(p.info.get("cmdline") or []).lower()
                procs_info.append((nm, cmd))
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue

        for item in self.apps:
            p_str = item["path"]
            if p_str.startswith(("http://", "https://")):
                continue
            fname = Path(p_str).name.lower()
            stem = Path(p_str).stem.lower()
            for nm, cmd in procs_info:
                if fname and (nm == fname or fname in cmd):
                    running.add(item["name"])
                    break
                if stem == "start-netrecon-web" and "netrecon.py" in cmd:
                    running.add(item["name"])
                    break
                if stem.startswith("launch-case") and stem.replace("launch-case", "") in cmd and "_gui.pyw" in cmd:
                    running.add(item["name"])
                    break
        return running

    def _poll_status(self) -> None:
        if not self.root.winfo_exists():
            return
        new_running = self._detect_running_keys()
        changed = new_running != self._running_keys
        self._running_keys = new_running

        ready_cnt = sum(1 for a in self.apps if self._target_exists(a["path"]))
        missing_cnt = len(self.apps) - ready_cnt

        self.card_tools.set(
            f"{ready_cnt} / {len(self.apps)}",
            f"{missing_cnt} missing path(s)" if missing_cnt else "All paths verified",
            color="alert" if missing_cnt else "blue",
            alert_hot=(missing_cnt > 0),
        )
        self.card_running.set(
            str(len(self._running_keys)),
            "Tool(s) currently active" if self._running_keys else "No tools running",
            color="mint",
        )
        if psutil is not None:
            cpu = psutil.cpu_percent(interval=None)
            ram = psutil.virtual_memory().percent
            self.card_sys.set(
                f"{cpu:.0f}% / {ram:.0f}%",
                "CPU / RAM live",
                color="alert" if (cpu >= 85 or ram >= 85) else "purple",
                alert_hot=(cpu >= 85 or ram >= 85),
            )
        else:
            self.card_sys.set("ONLINE", "CASEware v2.0", color="purple")

        if changed or not self.cards_frame.winfo_children():
            self._render_cards()

        self.root.after(2500, self._poll_status)

    def _target_exists(self, path_str: str) -> bool:
        if path_str.startswith(("http://", "https://")):
            return True
        return Path(path_str).exists()

    # -----------------------------------------------------------------------
    # Render Cards
    # -----------------------------------------------------------------------

    def _render_cards(self) -> None:
        for w in self.cards_frame.winfo_children():
            w.destroy()

        q = self._search_var.get().strip().lower()
        visible: list[tuple[int, dict]] = []
        for idx, item in enumerate(self.apps):
            is_run = item["name"] in self._running_keys
            if self._active_filter == "running" and not is_run:
                continue
            elif self._active_filter not in ("all", "running") and item["category"] != self._active_filter:
                continue
            if q:
                hay = f"{item['name']} {item['desc']} {item['category']} {item['path']}".lower()
                if q not in hay:
                    continue
            visible.append((idx, item))

        if not visible:
            tk.Label(
                self.cards_frame,
                text="No matching tools.\nClick '+ ADD TOOL' or 'SYNC SUITE & NETRECON' below.",
                bg=ct.SURFACE,
                fg=ct.TEXT_MUTED,
                font=ct.mono_font(self.root, 9),
                pady=40,
            ).pack()
            return

        for idx, item in visible:
            exists = self._target_exists(item["path"])
            is_run = item["name"] in self._running_keys

            stripe_col = ct.ALERT if not exists else (ct.MINT if is_run else (ct.BLUE if item["category"] == "CASEware" else ct.PURPLE))
            border_col = ct.ALERT if not exists else (ct.MINT if is_run else ct.BORDER)

            card = tk.Frame(
                self.cards_frame,
                bg=ct.BG_ELEV,
                highlightbackground=border_col,
                highlightthickness=1,
            )
            card.pack(fill=tk.X, pady=(0, 8), padx=(0, 4))

            # Left accent stripe
            tk.Frame(card, bg=stripe_col, width=3).pack(side=tk.LEFT, fill=tk.Y)

            body = tk.Frame(card, bg=ct.BG_ELEV, padx=12, pady=9)
            body.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

            # Top Row: Name + Category + Status pill
            top = tk.Frame(body, bg=ct.BG_ELEV)
            top.pack(fill=tk.X)

            tk.Label(
                top,
                text=item["name"],
                bg=ct.BG_ELEV,
                fg="#ffffff" if exists else ct.TEXT_MUTED,
                font=ct.mono_font(self.root, 10, bold=True),
            ).pack(side=tk.LEFT)

            cat_bg = ct.BLUE_DIM if item["category"] == "CASEware" else ct.PURPLE_DIM
            cat_fg = ct.BLUE if item["category"] == "CASEware" else ct.PURPLE_LIGHT
            tk.Label(
                top,
                text=item["category"].upper(),
                bg=cat_bg,
                fg=cat_fg,
                font=ct.mono_font(self.root, 6, bold=True),
                padx=5,
                pady=1,
            ).pack(side=tk.LEFT, padx=(8, 0))

            if is_run:
                st_txt, st_bg, st_fg = "RUNNING", ct.MINT_DIM, ct.MINT
            elif exists:
                st_txt, st_bg, st_fg = "READY", ct.SURFACE_2, ct.BLUE_MID
            else:
                st_txt, st_bg, st_fg = "MISSING", ct.ALERT_DIM, "#fda4af"

            tk.Label(
                top,
                text=st_txt,
                bg=st_bg,
                fg=st_fg,
                font=ct.mono_font(self.root, 6, bold=True),
                padx=5,
                pady=1,
            ).pack(side=tk.LEFT, padx=(5, 0))

            if item.get("admin"):
                tk.Label(
                    top,
                    text="UAC",
                    bg=ct.AMBER_DIM,
                    fg=ct.AMBER,
                    font=ct.mono_font(self.root, 6, bold=True),
                    padx=5,
                    pady=1,
                ).pack(side=tk.LEFT, padx=(5, 0))

            # Description & target file hint
            desc_txt = item["desc"] if exists else f"Missing target: {item['path']}"
            tk.Label(
                body,
                text=desc_txt,
                bg=ct.BG_ELEV,
                fg=ct.TEXT_SOFT if exists else "#fda4af",
                font=ct.sans_font(self.root, 8),
                anchor="w",
            ).pack(fill=tk.X, pady=(3, 1))

            target_label = item["path"] if item["path"].startswith(("http://", "https://")) else Path(item["path"]).name
            if item.get("args"):
                target_label += f"  {item['args']}"
            tk.Label(
                body,
                text=target_label,
                bg=ct.BG_ELEV,
                fg=ct.TEXT_MUTED,
                font=ct.mono_font(self.root, 7),
                anchor="w",
            ).pack(fill=tk.X)

            # Right Action Controls
            acts = tk.Frame(card, bg=ct.BG_ELEV, padx=10, pady=9)
            acts.pack(side=tk.RIGHT)

            launch_btn = ct.CyberButton(
                acts,
                text="LAUNCH" if exists else "LOCATE",
                variant="mint" if is_run else ("primary" if exists else "danger"),
                command=lambda i=idx: self.launch_tool(i),
                padx=11,
                pady=5,
                font_size=8,
            )
            launch_btn.pack(side=tk.LEFT, padx=(0, 5))

            edit_btn = ct.CyberButton(
                acts,
                text="EDIT",
                variant="default",
                command=lambda i=idx: self.edit_tool(i),
                padx=8,
                pady=5,
                font_size=7,
            )
            edit_btn.pack(side=tk.LEFT, padx=(0, 4))

            up_btn = ct.CyberButton(
                acts,
                text="↑",
                variant="ghost",
                command=lambda i=idx: self.move_tool(i, -1),
                padx=5,
                pady=5,
                font_size=7,
            )
            up_btn.pack(side=tk.LEFT, padx=(0, 2))
            up_btn.set_enabled(idx > 0)

            dn_btn = ct.CyberButton(
                acts,
                text="↓",
                variant="ghost",
                command=lambda i=idx: self.move_tool(i, 1),
                padx=5,
                pady=5,
                font_size=7,
            )
            dn_btn.pack(side=tk.LEFT, padx=(0, 4))
            dn_btn.set_enabled(idx < len(self.apps) - 1)

            del_btn = ct.CyberButton(
                acts,
                text="×",
                variant="ghost",
                command=lambda i=idx: self.remove_tool(i),
                padx=6,
                pady=5,
                font_size=8,
            )
            del_btn.pack(side=tk.LEFT)

    # -----------------------------------------------------------------------
    # Tool Actions
    # -----------------------------------------------------------------------

    def launch_tool(self, index: int) -> None:
        item = self.apps[index]
        path_str = item["path"]

        if path_str.startswith(("http://", "https://")):
            os.startfile(path_str)
            self.toast.show(f"Opening {item['name']}", ct.BLUE)
            return

        target = Path(path_str)
        if not target.exists():
            if messagebox.askyesno("Target Missing", f"Could not find:\n{target}\n\nBrowse to relocate it?"):
                new_path = filedialog.askopenfilename(
                    title=f"Locate {item['name']}",
                    initialdir=str(ct.suite_dir()),
                    filetypes=[("Executables & Scripts", "*.exe *.bat *.cmd *.pyw *.py"), ("All Files", "*.*")],
                )
                if new_path:
                    item["path"] = new_path
                    self._save_config()
                    self._render_cards()
                    target = Path(new_path)
                else:
                    return
            else:
                return

        workdir = item.get("workdir") or str(target.parent)
        args_str = item.get("args", "").strip()
        run_admin = bool(item.get("admin", False))

        try:
            ext = target.suffix.lower()
            if run_admin and sys.platform == "win32":
                if ext == ".pyw":
                    exe = _find_pythonw()
                    params = f'"{target}" {args_str}'.strip()
                else:
                    exe = str(target)
                    params = args_str
                ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, params, workdir, 1)
            elif ext == ".pyw":
                cmd = [_find_pythonw(), str(target)]
                if args_str:
                    cmd.extend(shlex.split(args_str, posix=False))
                subprocess.Popen(cmd, cwd=workdir)
            elif ext == ".py":
                cmd = [sys.executable, str(target)]
                if args_str:
                    cmd.extend(shlex.split(args_str, posix=False))
                subprocess.Popen(cmd, cwd=workdir)
            elif ext in (".bat", ".cmd"):
                cmd = ["cmd.exe", "/c", str(target)]
                if args_str:
                    cmd.extend(shlex.split(args_str, posix=False))
                subprocess.Popen(cmd, cwd=workdir, creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
            else:
                if args_str:
                    cmd = [str(target)] + shlex.split(args_str, posix=False)
                    subprocess.Popen(cmd, cwd=workdir)
                else:
                    os.startfile(str(target))
            self.toast.show(f"Launched {item['name']}", ct.MINT)
        except OSError as e:
            messagebox.showerror("Launch Error", f"Could not launch {item['name']}:\n{e}")

    def add_tool(self) -> None:
        dlg = ToolEditorDialog(self.root, "Add Tool to CASE DOCK")
        self.root.wait_window(dlg)
        if dlg.result:
            self.apps.append(dlg.result)
            self._save_config()
            self._render_cards()
            self.toast.show(f"Added {dlg.result['name']}", ct.MINT)

    def edit_tool(self, index: int) -> None:
        dlg = ToolEditorDialog(self.root, f"Edit — {self.apps[index]['name']}", initial=self.apps[index])
        self.root.wait_window(dlg)
        if dlg.result:
            self.apps[index] = dlg.result
            self._save_config()
            self._render_cards()
            self.toast.show(f"Updated {dlg.result['name']}", ct.BLUE)

    def move_tool(self, index: int, delta: int) -> None:
        new_idx = index + delta
        if 0 <= new_idx < len(self.apps):
            self.apps[index], self.apps[new_idx] = self.apps[new_idx], self.apps[index]
            self._save_config()
            self._render_cards()

    def remove_tool(self, index: int) -> None:
        name = self.apps[index]["name"]
        if messagebox.askyesno("Remove Tool", f"Remove '{name}' from CASE DOCK?"):
            self.apps.pop(index)
            self._save_config()
            self._render_cards()
            self.toast.show(f"Removed {name}", ct.PURPLE_LIGHT)

    def sync_known_tools(self) -> None:
        detected = default_apps()
        by_name = {a["name"].upper(): a for a in self.apps}
        updated = 0
        added = 0
        for d in detected:
            k = d["name"].upper()
            if k in by_name:
                by_name[k]["path"] = d["path"]
                by_name[k]["desc"] = d["desc"]
                by_name[k]["category"] = d["category"]
                if d.get("workdir"):
                    by_name[k]["workdir"] = d["workdir"]
                updated += 1
            else:
                self.apps.append(d)
                added += 1
        self._save_config()
        self._render_cards()
        self.toast.show(f"Synced suite ({updated} updated, {added} added)", ct.BLUE)

    def launch_all_caseware(self) -> None:
        launched = 0
        for idx, item in enumerate(self.apps):
            if item["category"] == "CASEware" and self._target_exists(item["path"]):
                self.launch_tool(idx)
                launched += 1
        if launched:
            self.toast.show(f"Launched {launched} CASEware tool(s)", ct.MINT)


if __name__ == "__main__":
    root = tk.Tk()
    app = DockApp(root)
    root.mainloop()
