"""Windows desktop entry point for Survey Capture Readiness."""

from __future__ import annotations

import ctypes
import json
import sys
import tkinter as tk
from collections import Counter
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from checker import inspect, receipt_bytes

# Dual theme tokens (Dark default + Light mode). All text pairs >= 4.5:1 WCAG AA.
THEMES = {
    "dark": {
        "bg_canvas": "#0B1724",
        "bg_header": "#0E1D2D",
        "bg_card": "#132436",
        "bg_card_header": "#1A2F44",
        "bg_input": "#0D1B29",
        "bg_table": "#0D1B29",
        "bg_table_alt": "#112234",
        "bg_table_sel": "#234766",
        "bg_btn": "#1E344A",
        "bg_btn_hover": "#284561",
        "bg_btn_pressed": "#16283A",
        "bg_btn_disabled": "#152536",
        "bg_ghost": "#132436",
        "bg_ghost_hover": "#1D3349",
        "border": "#274157",
        "border_input": "#35536B",
        "border_btn": "#3E5D77",
        "accent": "#D7FF5D",
        "accent_hover": "#E6FF8C",
        "accent_pressed": "#C2EA49",
        "accent_ink": "#0B1724",
        "teal": "#67BDB4",
        "text_primary": "#F2F7F9",
        "text_secondary": "#A7C0CD",
        "text_muted": "#87A2B1",
        "text_disabled": "#6B8396",
        "ready_bg": "#182C40",
        "ready_border": "#35536B",
        "ready_text": "#C8DCE6",
        "ready_dot": "#67BDB4",
        "review_bg": "#3A2429",
        "review_border": "#C66A50",
        "review_text": "#FFD5C5",
        "review_dot": "#FF9B70",
        "clear_bg": "#10322C",
        "clear_border": "#2DA88C",
        "clear_text": "#C9FFF0",
        "clear_dot": "#5CE6C4",
        "error_bg": "#421F26",
        "error_border": "#E05A5A",
        "error_text": "#FFD0D0",
        "error_dot": "#FF8080",
        "cat_missing": "#FF9A9A",
        "cat_time": "#FFBA82",
        "cat_dup": "#8ED9D2",
        "toggle_track": "#1E344A",
        "toggle_border": "#3E5D77",
        "toggle_thumb": "#D7FF5D",
        "help_bg": "#1A2F44",
        "help_hover": "#26445F",
        "help_border": "#67BDB4",
        "help_fg": "#F2F7F9",
        "callout_bg": "#183047",
        "callout_border": "#D7FF5D",
        "is_dark": True,
    },
    "light": {
        "bg_canvas": "#F2F5F9",
        "bg_header": "#FFFFFF",
        "bg_card": "#FFFFFF",
        "bg_card_header": "#EBF0F5",
        "bg_input": "#F8FAFC",
        "bg_table": "#FFFFFF",
        "bg_table_alt": "#F4F7FA",
        "bg_table_sel": "#DCEBFA",
        "bg_btn": "#EDF2F7",
        "bg_btn_hover": "#DFE7F0",
        "bg_btn_pressed": "#CFDCE9",
        "bg_btn_disabled": "#EDF1F5",
        "bg_ghost": "#F2F5F9",
        "bg_ghost_hover": "#E2E8F0",
        "border": "#D0DBE5",
        "border_input": "#BCCAD6",
        "border_btn": "#B7C5D3",
        "accent": "#1E3A5F",
        "accent_hover": "#274B7A",
        "accent_pressed": "#152B48",
        "accent_ink": "#FFFFFF",
        "teal": "#0E7490",
        "text_primary": "#0F172A",
        "text_secondary": "#334155",
        "text_muted": "#475569",
        "text_disabled": "#8A99AA",
        "ready_bg": "#EDF2F7",
        "ready_border": "#CBD5E1",
        "ready_text": "#1E293B",
        "ready_dot": "#0E7490",
        "review_bg": "#FEF3E7",
        "review_border": "#D97706",
        "review_text": "#7C2D12",
        "review_dot": "#C2410C",
        "clear_bg": "#E6F6F0",
        "clear_border": "#059669",
        "clear_text": "#065F46",
        "clear_dot": "#059669",
        "error_bg": "#FEECEE",
        "error_border": "#DC2626",
        "error_text": "#7F1D1D",
        "error_dot": "#DC2626",
        "cat_missing": "#B91C1C",
        "cat_time": "#B45309",
        "cat_dup": "#0F766E",
        "toggle_track": "#CBD5E1",
        "toggle_border": "#94A3B8",
        "toggle_thumb": "#FFFFFF",
        "help_bg": "#EBF0F5",
        "help_hover": "#DCE5EF",
        "help_border": "#1E3A5F",
        "help_fg": "#0F172A",
        "callout_bg": "#FFFFFF",
        "callout_border": "#1E3A5F",
        "is_dark": False,
    },
}

# Backwards-compatible reference for external scripts/tests
PALETTE = THEMES["dark"]

FINDING_LABELS = {
    "MISSING_FILE": "Missing file",
    "UNKNOWN_TIME_BASE": "Unknown time base",
    "TIME_BASE_MISMATCH": "Time base mismatch",
    "MALFORMED_TIMESTAMP": "Malformed timestamp",
    "OUT_OF_SPAN": "Outside span",
    "DUPLICATE_CAPTURE_ID": "Duplicate ID",
    "DUPLICATE_FILE_NAME": "Duplicate file name",
    "DUPLICATE_CAPTURED_AT": "Duplicate timestamp",
    "UNREFERENCED_FILE": "Unreferenced JPEG",
}

SORT_MODES = ("latest", "asc", "desc")
SORT_MODE_LABELS = {"latest": "Latest", "asc": "A→Z", "desc": "Z→A"}


def _enable_windows_dpi_awareness() -> None:
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def _apply_windows_titlebar_theme(window: tk.Tk, is_dark: bool) -> None:
    if sys.platform != "win32":
        return
    try:
        window.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id())
        if not hwnd:
            hwnd = window.winfo_id()
        value = ctypes.c_int(1 if is_dark else 0)
        for attr in (20, 19):
            res = ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, attr, ctypes.byref(value), ctypes.sizeof(value)
            )
            if res == 0:
                break
    except Exception:
        pass


def _asset_path(*parts: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base.joinpath(*parts)


def _category_tag(code: str) -> str:
    if code == "MISSING_FILE":
        return "missing"
    if code in {"OUT_OF_SPAN", "MALFORMED_TIMESTAMP", "UNKNOWN_TIME_BASE", "TIME_BASE_MISMATCH"}:
        return "time"
    return "dup"


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _lerp_color(c1: str, c2: str, t: float) -> str:
    t = max(0.0, min(1.0, t))
    r1, g1, b1 = _hex_to_rgb(c1)
    r2, g2, b2 = _hex_to_rgb(c2)
    return f"#{int(r1 + (r2 - r1) * t):02x}{int(g1 + (g2 - g1) * t):02x}{int(b1 + (b2 - b1) * t):02x}"


def _round_rect_points(x1: float, y1: float, x2: float, y2: float, r: float) -> list[float]:
    r = max(1.0, min(r, (x2 - x1) / 2.0, (y2 - y1) / 2.0))
    return [
        x1 + r, y1,
        x2 - r, y1,
        x2, y1,
        x2, y1 + r,
        x2, y2 - r,
        x2, y2,
        x2 - r, y2,
        x1 + r, y2,
        x1, y2,
        x1, y2 - r,
        x1, y1 + r,
        x1, y1,
    ]


def draw_rounded_rect(canvas: tk.Canvas, x1: float, y1: float, x2: float, y2: float, r: float, **kwargs) -> int:
    pts = _round_rect_points(x1, y1, x2, y2, r)
    return canvas.create_polygon(pts, smooth=True, splinesteps=24, **kwargs)


class RoundedButton(tk.Canvas):
    """Canvas-drawn rounded button with smooth hover interpolation and ttk-compatible API."""

    def __init__(
        self,
        parent: tk.Widget,
        text: str,
        command,
        bg_outer: str,
        fill: str,
        hover_fill: str,
        press_fill: str,
        disabled_fill: str,
        fg: str,
        disabled_fg: str,
        border: str,
        font=("Segoe UI", 9),
        radius: int = 10,
        pad_x: int = 16,
        pad_y: int = 8,
        height: int = 36,
        min_width: int = 0,
        state: str = "normal",
        underline: int = -1,
        **kwargs,
    ) -> None:
        self._text = text
        self._command = command
        self._bg_outer = bg_outer
        self._fill = fill
        self._hover_fill = hover_fill
        self._press_fill = press_fill
        self._disabled_fill = disabled_fill
        self._fg = fg
        self._disabled_fg = disabled_fg
        self._border = border
        self._font = font
        self._radius = radius
        self._pad_x = pad_x
        self._height = height
        self._min_width = min_width
        self._state = state
        self._underline = underline
        self._current_fill = disabled_fill if state == "disabled" else fill
        self._hover_t = 0.0
        self._hover_target = 0.0
        self._anim_id: str | None = None
        self._focused = False

        # Compute width from text
        tmp = tk.Label(parent, text=text, font=font)
        req_w = max(min_width, tmp.winfo_reqwidth() + pad_x * 2)
        tmp.destroy()

        super().__init__(
            parent,
            width=req_w,
            height=height,
            bg=bg_outer,
            highlightthickness=0,
            bd=0,
            takefocus=1 if state != "disabled" else 0,
            cursor="hand2" if state != "disabled" else "arrow",
            **kwargs,
        )
        self.bind("<Configure>", lambda _e: self._redraw())
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.bind("<FocusIn>", self._on_focus_in)
        self.bind("<FocusOut>", self._on_focus_out)
        self.bind("<Return>", lambda _e: self.invoke())
        self.bind("<space>", lambda _e: self.invoke())
        self._redraw()

    def set_theme_colors(
        self,
        bg_outer: str,
        fill: str,
        hover_fill: str,
        press_fill: str,
        disabled_fill: str,
        fg: str,
        disabled_fg: str,
        border: str,
    ) -> None:
        self._bg_outer = bg_outer
        self._fill = fill
        self._hover_fill = hover_fill
        self._press_fill = press_fill
        self._disabled_fill = disabled_fill
        self._fg = fg
        self._disabled_fg = disabled_fg
        self._border = border
        self._current_fill = disabled_fill if self._state == "disabled" else _lerp_color(fill, hover_fill, self._hover_t)
        super().configure(bg=bg_outer)
        self._redraw()

    def _redraw(self) -> None:
        self.delete("all")
        w = max(2, self.winfo_width() if self.winfo_width() > 2 else int(self["width"]))
        h = max(2, self.winfo_height() if self.winfo_height() > 2 else int(self["height"]))
        disabled = self._state == "disabled"
        fill = self._disabled_fill if disabled else self._current_fill
        fg = self._disabled_fg if disabled else self._fg
        border = self._border if not self._focused else self._fg
        draw_rounded_rect(self, 1, 1, w - 1, h - 1, self._radius, fill=fill, outline=border, width=1.5 if self._focused else 1)
        self.create_text(w / 2, h / 2, text=self._text, fill=fg, font=self._font)

    def _step_hover(self) -> None:
        self._anim_id = None
        if self._state == "disabled":
            return
        diff = self._hover_target - self._hover_t
        if abs(diff) < 0.04:
            self._hover_t = self._hover_target
        else:
            self._hover_t += diff * 0.35
            self._anim_id = self.after(16, self._step_hover)
        self._current_fill = _lerp_color(self._fill, self._hover_fill, self._hover_t)
        self._redraw()

    def _on_enter(self, _e=None) -> None:
        if self._state == "disabled":
            return
        self._hover_target = 1.0
        if self._anim_id is None:
            self._step_hover()

    def _on_leave(self, _e=None) -> None:
        self._hover_target = 0.0
        if self._anim_id is None:
            self._step_hover()

    def _on_press(self, _e=None) -> None:
        if self._state == "disabled":
            return
        self._current_fill = self._press_fill
        self._redraw()

    def _on_release(self, event=None) -> None:
        if self._state == "disabled":
            return
        self._current_fill = _lerp_color(self._fill, self._hover_fill, self._hover_t)
        self._redraw()
        if event is not None:
            if 0 <= event.x <= self.winfo_width() and 0 <= event.y <= self.winfo_height():
                self.invoke()

    def _on_focus_in(self, _e=None) -> None:
        self._focused = True
        self._redraw()

    def _on_focus_out(self, _e=None) -> None:
        self._focused = False
        self._redraw()

    def invoke(self) -> None:
        if self._state != "disabled" and self._command is not None:
            self._command()

    def instate(self, statespec) -> bool:
        if "disabled" in statespec:
            return self._state == "disabled"
        return False

    def configure(self, cnf=None, **kw):
        if "state" in kw:
            self._state = kw.pop("state")
            self._current_fill = self._disabled_fill if self._state == "disabled" else _lerp_color(self._fill, self._hover_fill, self._hover_t)
            super().configure(
                cursor="hand2" if self._state != "disabled" else "arrow",
                takefocus=1 if self._state != "disabled" else 0,
            )
            self._redraw()
        if "text" in kw:
            self._text = kw.pop("text")
            self._redraw()
        if cnf or kw:
            return super().configure(cnf, **kw)
        return None

    config = configure


class RoundedFrame(tk.Canvas):
    """Canvas wrapper providing macOS-style rounded corners around any inner tk.Frame."""

    def __init__(
        self,
        parent: tk.Widget,
        bg_outer: str,
        fill: str,
        border: str,
        radius: int = 14,
        border_width: int = 1,
        pad: int = 1,
        auto_height: bool = True,
    ) -> None:
        super().__init__(parent, bg=bg_outer, highlightthickness=0, bd=0)
        self._bg_outer = bg_outer
        self._fill = fill
        self._border = border
        self._radius = radius
        self._border_width = border_width
        self._pad = pad
        self._auto_height = auto_height
        self.inner = tk.Frame(self, bg=fill, bd=0, highlightthickness=0)
        self._win_id = self.create_window(pad + 1, pad + 1, window=self.inner, anchor="nw")
        self.bind("<Configure>", self._on_configure)
        if self._auto_height:
            self.inner.bind("<Configure>", self._sync_height)

    def _on_configure(self, event) -> None:
        w = max(4, event.width)
        h = max(4, event.height)
        inset = self._pad + max(2, int(self._radius * 0.4))
        self.itemconfigure(self._win_id, width=max(1, w - inset * 2))
        if not self._auto_height:
            self.itemconfigure(self._win_id, height=max(1, h - inset * 2))
        self._redraw(w, h)

    def _sync_height(self, _event=None) -> None:
        inset = self._pad + max(2, int(self._radius * 0.4))
        req_h = self.inner.winfo_reqheight() + inset * 2
        if abs(self.winfo_reqheight() - req_h) > 1:
            self.configure(height=req_h)
        w = max(4, self.winfo_width())
        h = max(4, self.winfo_height())
        self._redraw(w, h)

    def _redraw(self, w: int, h: int) -> None:
        self.delete("bg_rect")
        draw_rounded_rect(
            self,
            1,
            1,
            w - 1,
            h - 1,
            self._radius,
            fill=self._fill,
            outline=self._border,
            width=self._border_width,
            tags=("bg_rect",),
        )
        self.tag_lower("bg_rect")

    def set_colors(self, bg_outer: str | None = None, fill: str | None = None, border: str | None = None) -> None:
        if bg_outer is not None:
            self._bg_outer = bg_outer
            self.configure(bg=bg_outer)
        if fill is not None:
            self._fill = fill
            self.inner.configure(bg=fill)
        if border is not None:
            self._border = border
        self._redraw(max(4, self.winfo_width()), max(4, self.winfo_height()))


class ThemeToggleSwitch(tk.Canvas):
    """Animated rounded pill switch toggling Dark / Light mode."""

    def __init__(self, parent: tk.Widget, is_dark: bool, on_toggle, theme: dict) -> None:
        super().__init__(parent, width=56, height=30, bg=theme["bg_header"], highlightthickness=0, bd=0, cursor="hand2", takefocus=1)
        self._is_dark = is_dark
        self._on_toggle = on_toggle
        self._theme = theme
        self._pos = 0.0 if is_dark else 1.0  # 0 = dark (left/moon), 1 = light (right/sun)
        self._anim_id: str | None = None
        self.bind("<Button-1>", lambda _e: self._on_toggle())
        self.bind("<Return>", lambda _e: self._on_toggle())
        self.bind("<space>", lambda _e: self._on_toggle())
        self._redraw()

    def update_state(self, is_dark: bool, theme: dict) -> None:
        self._is_dark = is_dark
        self._theme = theme
        self.configure(bg=theme["bg_header"])
        target = 0.0 if is_dark else 1.0
        if self._anim_id is not None:
            self.after_cancel(self._anim_id)
            self._anim_id = None
        self._animate_to(target)

    def _animate_to(self, target: float) -> None:
        diff = target - self._pos
        if abs(diff) < 0.03:
            self._pos = target
            self._anim_id = None
            self._redraw()
            return
        self._pos += diff * 0.3
        self._redraw()
        self._anim_id = self.after(16, lambda: self._animate_to(target))

    def _redraw(self) -> None:
        self.delete("all")
        t = self._theme
        draw_rounded_rect(self, 1, 2, 55, 28, 13, fill=t["toggle_track"], outline=t["toggle_border"], width=1)
        # Tiny moon glyph (left) and sun glyph (right)
        self.create_text(16, 15, text="☾", fill=t["text_muted"], font=("Segoe UI", 9))
        self.create_text(40, 15, text="☀", fill=t["text_muted"], font=("Segoe UI", 9))
        cx = 15 + self._pos * 26
        self.create_oval(cx - 10, 5, cx + 10, 25, fill=t["toggle_thumb"], outline=t["toggle_border"], width=1)
        glyph = "☾" if self._is_dark else "☀"
        glyph_fg = "#0B1724" if self._is_dark else "#B45309"
        self.create_text(cx, 15, text=glyph, fill=glyph_fg, font=("Segoe UI", 9, "bold"))


class SurveyCaptureApp(tk.Tk):
    def __init__(self) -> None:
        _enable_windows_dpi_awareness()
        super().__init__()
        self.title("Survey Capture Readiness")
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        win_w = min(1180, max(940, sw - 80))
        win_h = min(880, max(700, sh - 70))
        self.geometry(f"{win_w}x{win_h}")
        self.minsize(880, 660)

        self.theme_mode: str = "dark"
        self._theme: dict = THEMES[self.theme_mode]
        self.configure(bg=self._theme["bg_canvas"])

        ico = _asset_path("assets", "app.ico")
        if ico.is_file():
            try:
                self.iconbitmap(default=str(ico))
            except tk.TclError:
                pass

        self.receipt: dict | None = None
        self.checked_folder: Path | None = None
        self.checked_manifest: Path | None = None
        self.active_filter: str = "ALL"
        self.sort_col: str = "code"
        self.sort_mode: str = "latest"  # cycles: latest -> asc -> desc -> latest
        self.status_state: str = "ready"
        self._banner_anim_id: str | None = None
        self._filter_buttons: dict[str, tk.Button] = {}
        self._entry_wraps: dict[str, RoundedFrame] = {}
        self._entries: dict[str, tk.Entry] = {}
        self._cards: list[tuple[RoundedFrame, tk.Frame, tk.Label, tk.Canvas, int]] = []
        self._field_labels: list[tk.Label] = []
        self._section_dividers: list[tk.Frame] = []

        # Help tour state
        self._tour_active: bool = False
        self._tour_step: int = 0
        self._tour_overlay: tk.Canvas | None = None
        self._tour_pulse_phase: float = 0.0
        self._tour_anim_id: str | None = None
        self._tour_callout: tk.Frame | None = None

        self.folder_var = tk.StringVar()
        self.manifest_var = tk.StringVar()
        self.start_var = tk.StringVar()
        self.end_var = tk.StringVar()
        self.time_base_var = tk.StringVar(value="UTC")
        self.status_var = tk.StringVar(value="Ready to check.")

        self._configure_styles()
        self._build()
        _apply_windows_titlebar_theme(self, is_dark=True)
        self.folder_entry.focus_set()
        self.after_idle(self.folder_entry.focus_set)

    @property
    def sort_reverse(self) -> bool:
        return self.sort_mode == "desc"

    def _configure_styles(self) -> None:
        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        p = self._theme
        style.configure(".", background=p["bg_canvas"], foreground=p["text_primary"], font=("Segoe UI", 9))

        style.configure(
            "Survey.Treeview",
            background=p["bg_table"],
            fieldbackground=p["bg_table"],
            foreground=p["text_primary"],
            bordercolor=p["bg_table"],
            lightcolor=p["bg_table"],
            darkcolor=p["bg_table"],
            borderwidth=0,
            relief="flat",
            rowheight=30,
            font=("Segoe UI", 9),
        )
        style.layout("Survey.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
        style.map(
            "Survey.Treeview",
            background=[("selected", p["bg_table_sel"])],
            foreground=[("selected", p["text_primary"])],
        )
        style.configure(
            "Survey.Treeview.Heading",
            background=p["bg_card_header"],
            foreground=p["text_secondary"],
            bordercolor=p["border"],
            lightcolor=p["bg_card_header"],
            darkcolor=p["border"],
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            padding=(10, 7),
        )
        style.map(
            "Survey.Treeview.Heading",
            background=[("active", p["bg_btn_hover"])],
            foreground=[("active", p["text_primary"])],
        )

        for orient in ("Vertical", "Horizontal"):
            style.configure(
                f"Themed.{orient}.TScrollbar",
                background=p["bg_btn"],
                troughcolor=p["bg_input"],
                bordercolor=p["bg_input"],
                arrowcolor=p["text_secondary"],
                lightcolor=p["bg_btn"],
                darkcolor=p["bg_btn"],
                relief="flat",
            )
            style.map(
                f"Themed.{orient}.TScrollbar",
                background=[("active", p["bg_btn_hover"]), ("pressed", p["teal"])],
            )

    def _build(self) -> None:
        p = self._theme

        # Header band (clean: NO "READ-ONLY" label and NO "READY" pill)
        self.header = tk.Frame(self, bg=p["bg_header"], highlightthickness=0)
        self.header.pack(fill="x")
        self.header_inner = tk.Frame(self.header, bg=p["bg_header"], padx=24, pady=10)
        self.header_inner.pack(fill="x")

        self.left_head = tk.Frame(self.header_inner, bg=p["bg_header"])
        self.left_head.pack(side="left", fill="x", expand=True)

        self.badge_canvas = tk.Canvas(self.left_head, width=40, height=40, bg=p["bg_header"], highlightthickness=0, bd=0)
        self.badge_canvas.pack(side="left", padx=(0, 13), pady=1)
        self._draw_badge()

        self.title_stack = tk.Frame(self.left_head, bg=p["bg_header"])
        self.title_stack.pack(side="left", fill="x")
        self.eyebrow_lbl = tk.Label(
            self.title_stack,
            text="LOCAL SURVEY WORKFLOW",
            bg=p["bg_header"],
            fg=p["accent"],
            font=("Segoe UI", 8, "bold"),
        )
        self.eyebrow_lbl.pack(anchor="w")
        self.title_lbl = tk.Label(
            self.title_stack,
            text="Survey Capture Readiness",
            bg=p["bg_header"],
            fg=p["text_primary"],
            font=("Segoe UI", 17, "bold"),
        )
        self.title_lbl.pack(anchor="w")
        self.subtitle_lbl = tk.Label(
            self.title_stack,
            text="Check capture manifests against local JPEG files.",
            bg=p["bg_header"],
            fg=p["text_secondary"],
            font=("Segoe UI", 9),
        )
        self.subtitle_lbl.pack(anchor="w")

        self.header_div = tk.Frame(self, bg=p["border"], height=1)
        self.header_div.pack(fill="x")
        self._section_dividers.append(self.header_div)

        # Bottom footer packed FIRST so it stays pinned at every window height
        self.footer_wrap = tk.Frame(self, bg=p["bg_header"])
        self.footer_wrap.pack(side="bottom", fill="x")
        self.footer_div = tk.Frame(self.footer_wrap, bg=p["border"], height=1)
        self.footer_div.pack(fill="x")
        self._section_dividers.append(self.footer_div)

        self.footer = tk.Frame(self.footer_wrap, bg=p["bg_header"], padx=24, pady=10)
        self.footer.pack(fill="x")

        # Bottom-left: generous Help "?" circle + Light/Dark toggle switch
        self.footer_controls = tk.Frame(self.footer, bg=p["bg_header"])
        self.footer_controls.pack(side="left", padx=(0, 20))

        self.help_button = tk.Canvas(
            self.footer_controls,
            width=36,
            height=36,
            bg=p["bg_header"],
            highlightthickness=0,
            bd=0,
            cursor="hand2",
            takefocus=1,
        )
        self.help_button.pack(side="left", padx=(0, 14))
        self._help_hover = False
        self._draw_help_button()
        self.help_button.bind("<Enter>", lambda _e: self._set_help_hover(True))
        self.help_button.bind("<Leave>", lambda _e: self._set_help_hover(False))
        self.help_button.bind("<Button-1>", lambda _e: self._start_help_tour())
        self.help_button.bind("<Return>", lambda _e: self._start_help_tour())
        self.help_button.bind("<space>", lambda _e: self._start_help_tour())

        self.theme_toggle = ThemeToggleSwitch(
            self.footer_controls, is_dark=True, on_toggle=self._toggle_theme, theme=p
        )
        self.theme_toggle.pack(side="left", padx=(0, 10))

        self.theme_lbl = tk.Label(
            self.footer_controls,
            text="Dark",
            bg=p["bg_header"],
            fg=p["text_secondary"],
            font=("Segoe UI", 8, "bold"),
        )
        self.theme_lbl.pack(side="left")

        # Footer center/right status & disclaimer
        self.footer_status = tk.Frame(self.footer, bg=p["bg_header"])
        self.footer_status.pack(side="left", fill="x", expand=True)
        self.footer_status_lbl = tk.Label(
            self.footer_status,
            textvariable=self.status_var,
            bg=p["bg_header"],
            fg=p["text_primary"],
            font=("Segoe UI", 9, "bold"),
        )
        self.footer_status_lbl.pack(anchor="w")
        self.footer_disclaimer = tk.Label(
            self.footer_status,
            text="A clear local check does not verify survey accuracy or vendor acceptance.",
            bg=p["bg_header"],
            fg=p["text_muted"],
            font=("Segoe UI", 8),
        )
        self.footer_disclaimer.pack(anchor="w")

        self.footer_version = tk.Label(
            self.footer,
            text="WINDOWS DESKTOP  ·  V1.1",
            bg=p["bg_header"],
            fg=p["text_muted"],
            font=("Segoe UI", 7, "bold"),
        )
        self.footer_version.pack(side="right", anchor="center")

        # Main workspace container
        self.outer = tk.Frame(self, bg=p["bg_canvas"], padx=24, pady=12)
        self.outer.pack(fill="both", expand=True)

        # Card 1: Select local inputs (clean headers — guide text moved to ? Help tour)
        inputs_card, inputs = self._make_card(self.outer, "1", "SELECT LOCAL INPUTS")
        inputs_card.pack(fill="x")
        self.folder_entry, self.folder_btn = self._path_row(
            inputs, 0, "Capture folder", self.folder_var, self._choose_folder, "Choose folder…", "folder"
        )
        self.manifest_entry, self.manifest_btn = self._path_row(
            inputs, 1, "Manifest file", self.manifest_var, self._choose_manifest, "Choose manifest…", "manifest"
        )

        # Card 2: Observation span
        self.span_card, span = self._make_card(self.outer, "2", "OBSERVATION SPAN")
        self.span_card.pack(fill="x", pady=(10, 0))
        self.start_entry = self._span_field(span, 0, "Start (ISO 8601)", self.start_var, "start", padx=(0, 12))
        self.end_entry = self._span_field(span, 1, "End (ISO 8601)", self.end_var, "end", padx=(0, 12))
        self.time_base_entry = self._span_field(span, 2, "Time base label", self.time_base_var, "time_base", padx=(0, 0))
        span.columnconfigure(0, weight=2)
        span.columnconfigure(1, weight=2)
        span.columnconfigure(2, weight=1)

        # Action bar (clean rounded buttons)
        self.actions = tk.Frame(self.outer, bg=p["bg_canvas"], pady=10)
        self.actions.pack(fill="x")

        self.run_button = RoundedButton(
            self.actions,
            text="Run local check",
            command=self._run_check,
            bg_outer=p["bg_canvas"],
            fill=p["accent"],
            hover_fill=p["accent_hover"],
            press_fill=p["accent_pressed"],
            disabled_fill=p["bg_btn_disabled"],
            fg=p["accent_ink"],
            disabled_fg=p["text_disabled"],
            border=p["accent"],
            font=("Segoe UI", 9, "bold"),
            radius=10,
            pad_x=18,
            height=38,
        )
        self.run_button.pack(side="left")

        self.save_button = RoundedButton(
            self.actions,
            text="Save JSON receipt…",
            command=self._save_receipt,
            bg_outer=p["bg_canvas"],
            fill=p["bg_btn"],
            hover_fill=p["bg_btn_hover"],
            press_fill=p["bg_btn_pressed"],
            disabled_fill=p["bg_btn_disabled"],
            fg=p["text_primary"],
            disabled_fg=p["text_disabled"],
            border=p["border_btn"],
            radius=10,
            pad_x=16,
            height=38,
            state="disabled",
        )
        self.save_button.pack(side="left", padx=(8, 0))

        self.copy_button = RoundedButton(
            self.actions,
            text="Copy JSON",
            command=self._copy_receipt,
            bg_outer=p["bg_canvas"],
            fill=p["bg_btn"],
            hover_fill=p["bg_btn_hover"],
            press_fill=p["bg_btn_pressed"],
            disabled_fill=p["bg_btn_disabled"],
            fg=p["text_primary"],
            disabled_fg=p["text_disabled"],
            border=p["border_btn"],
            radius=10,
            pad_x=14,
            height=38,
            state="disabled",
        )
        self.copy_button.pack(side="left", padx=(8, 0))

        self.clear_button = RoundedButton(
            self.actions,
            text="Clear",
            command=self._clear_all,
            bg_outer=p["bg_canvas"],
            fill=p["bg_ghost"],
            hover_fill=p["bg_ghost_hover"],
            press_fill=p["bg_btn_pressed"],
            disabled_fill=p["bg_btn_disabled"],
            fg=p["text_secondary"],
            disabled_fg=p["text_disabled"],
            border=p["border"],
            radius=10,
            pad_x=14,
            height=38,
        )
        self.clear_button.pack(side="left", padx=(8, 0))

        # Card 3: Findings
        self.results_card, results = self._make_card(self.outer, "3", "FINDINGS", auto_height=False)
        self.results_card.pack(fill="both", expand=True)
        # Sort hint placed cleanly in the open right side of the FINDINGS header (never overlaps columns)
        findings_head = self._cards[-1][1]
        self.sort_hint = tk.Label(
            findings_head,
            text="Click a column header to sort: Latest → A→Z → Z→A",
            bg=p["bg_card"],
            fg=p["text_muted"],
            font=("Segoe UI", 8),
        )
        self.sort_hint.pack(side="right")

        # Rounded semantic banner
        self.banner_wrap = RoundedFrame(results, bg_outer=p["bg_card"], fill=p["ready_bg"], border=p["ready_border"], radius=10)
        self.banner_wrap.pack(fill="x", pady=(0, 6))
        banner_in = self.banner_wrap.inner
        banner_row = tk.Frame(banner_in, bg=p["ready_bg"], padx=10, pady=4)
        banner_row.pack(fill="x")
        self.banner_row = banner_row
        self.banner_dot = tk.Label(banner_row, text="●", bg=p["ready_bg"], fg=p["ready_dot"], font=("Segoe UI", 9))
        self.banner_dot.pack(side="left", padx=(0, 8))
        self.banner_title = tk.Label(
            banner_row,
            text="Awaiting local check",
            bg=p["ready_bg"],
            fg=p["ready_text"],
            font=("Segoe UI", 9, "bold"),
        )
        self.banner_title.pack(side="left")
        self.banner_meta = tk.Label(
            banner_row,
            text="",
            bg=p["ready_bg"],
            fg=p["text_secondary"],
            font=("Segoe UI", 8),
        )
        self.banner_meta.pack(side="right")

        # Filter chips row (shown dynamically when findings exist)
        self.chips_bar = tk.Frame(results, bg=p["bg_card"])

        # Rounded Treeview container
        self.table_wrap = RoundedFrame(
            results,
            bg_outer=p["bg_card"],
            fill=p["bg_table"],
            border=p["border"],
            radius=10,
            pad=1,
            auto_height=False,
        )
        self.table_wrap.pack(fill="both", expand=True)
        table = self.table_wrap.inner

        self.tree = ttk.Treeview(
            table,
            columns=("code", "file", "capture", "time"),
            show="headings",
            style="Survey.Treeview",
            height=5,
            selectmode="browse",
        )
        self._column_titles = {
            "code": "Finding",
            "file": "File",
            "capture": "Capture ID",
            "time": "Captured at",
        }
        for col, width, stretch in (
            ("code", 240, False),
            ("file", 230, True),
            ("capture", 150, False),
            ("time", 260, True),
        ):
            self.tree.heading(col, text=self._column_titles[col], command=lambda c=col: self._sort_by(c), anchor="w")
            self.tree.column(col, width=width, minwidth=110, stretch=stretch, anchor="w")

        self._apply_tree_tags()

        self.scroll_y = ttk.Scrollbar(table, orient="vertical", style="Themed.Vertical.TScrollbar", command=self.tree.yview)
        self.scroll_x = ttk.Scrollbar(table, orient="horizontal", style="Themed.Horizontal.TScrollbar", command=self.tree.xview)
        self.tree.configure(yscrollcommand=self.scroll_y.set, xscrollcommand=self.scroll_x.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        self.scroll_y.grid(row=0, column=1, sticky="ns")
        self.scroll_x.grid(row=1, column=0, sticky="ew")
        table.rowconfigure(0, weight=1)
        table.columnconfigure(0, weight=1)

        self.empty_state = tk.Label(
            self.tree,
            text="Run a local check to see findings.",
            bg=p["bg_table"],
            fg=p["text_secondary"],
            font=("Segoe UI", 10),
        )
        self._show_empty_state("Run a local check to see findings.")

        # Keyboard shortcuts (return "break" suppresses default Windows Alt menu ding)
        self.bind("<Control-Return>", lambda _event: self._shortcut(self._run_check))
        self.bind("<Alt-KeyPress-f>", lambda _event: self._shortcut(self._choose_folder))
        self.bind("<Alt-KeyPress-F>", lambda _event: self._shortcut(self._choose_folder))
        self.bind("<Alt-KeyPress-m>", lambda _event: self._shortcut(self._choose_manifest))
        self.bind("<Alt-KeyPress-M>", lambda _event: self._shortcut(self._choose_manifest))
        self.bind("<Alt-KeyPress-r>", lambda _event: self._shortcut(self._run_check))
        self.bind("<Alt-KeyPress-R>", lambda _event: self._shortcut(self._run_check))
        self.bind("<Alt-KeyPress-s>", lambda _event: self._shortcut(self._save_receipt))
        self.bind("<Alt-KeyPress-S>", lambda _event: self._shortcut(self._save_receipt))
        self.bind("<Escape>", self._on_escape)

    def _draw_badge(self) -> None:
        p = self._theme
        c = self.badge_canvas
        c.delete("all")
        c.configure(bg=p["bg_header"])
        draw_rounded_rect(c, 2, 2, 38, 38, 11, fill=p["bg_card"], outline=p["teal"], width=1.5)
        c.create_oval(10, 10, 30, 30, outline=p["accent"], width=2)
        c.create_line(20, 4, 20, 9, fill=p["teal"], width=2)
        c.create_line(20, 31, 20, 36, fill=p["teal"], width=2)
        c.create_line(4, 20, 9, 20, fill=p["teal"], width=2)
        c.create_line(31, 20, 36, 20, fill=p["teal"], width=2)
        c.create_oval(16, 16, 24, 24, fill=p["accent"], outline="")

    def _draw_help_button(self) -> None:
        p = self._theme
        c = self.help_button
        c.delete("all")
        c.configure(bg=p["bg_header"])
        fill = p["help_hover"] if self._help_hover else p["help_bg"]
        c.create_oval(2, 2, 34, 34, fill=fill, outline=p["help_border"], width=1.5)
        c.create_text(18, 18, text="?", fill=p["help_fg"], font=("Segoe UI", 13, "bold"))

    def _set_help_hover(self, hovering: bool) -> None:
        self._help_hover = hovering
        self._draw_help_button()

    def _apply_tree_tags(self) -> None:
        p = self._theme
        self.tree.tag_configure("odd", background=p["bg_table_alt"])
        self.tree.tag_configure("even", background=p["bg_table"])
        self.tree.tag_configure("missing", foreground=p["cat_missing"])
        self.tree.tag_configure("time", foreground=p["cat_time"])
        self.tree.tag_configure("dup", foreground=p["cat_dup"])

    @staticmethod
    def _shortcut(callback) -> str:
        callback()
        return "break"

    def _on_escape(self, _event=None) -> str | None:
        if self._tour_active:
            self._end_help_tour()
            return "break"
        return None

    def _make_card(self, parent: tk.Widget, step: str, title: str, auto_height: bool = True) -> tuple[RoundedFrame, tk.Frame]:
        p = self._theme
        card = RoundedFrame(
            parent,
            bg_outer=p["bg_canvas"],
            fill=p["bg_card"],
            border=p["border"],
            radius=14,
            pad=2,
            auto_height=auto_height,
        )
        head = tk.Frame(card.inner, bg=p["bg_card"], padx=10, pady=3)
        head.pack(fill="x")
        dot = tk.Canvas(head, width=20, height=20, bg=p["bg_card"], highlightthickness=0, bd=0)
        dot.pack(side="left", padx=(0, 8))
        dot.create_oval(1, 1, 19, 19, fill=p["accent"], outline="")
        dot.create_text(10, 10, text=step, fill=p["accent_ink"], font=("Segoe UI", 8, "bold"))
        title_lbl = tk.Label(head, text=title, bg=p["bg_card"], fg=p["text_primary"], font=("Segoe UI", 9, "bold"))
        title_lbl.pack(side="left")
        div = tk.Frame(card.inner, bg=p["border"], height=1)
        div.pack(fill="x", pady=(4, 6))
        self._section_dividers.append(div)
        body = tk.Frame(card.inner, bg=p["bg_card"], padx=10, pady=4)
        body.pack(fill="both", expand=True)
        self._cards.append((card, head, title_lbl, dot, int(step)))
        return card, body

    def _styled_entry(self, parent: tk.Widget, variable: tk.StringVar, key: str, mono: bool = False) -> tk.Entry:
        p = self._theme
        wrap = RoundedFrame(parent, bg_outer=p["bg_card"], fill=p["bg_input"], border=p["border_input"], radius=9, pad=1)
        entry = tk.Entry(
            wrap.inner,
            textvariable=variable,
            bg=p["bg_input"],
            fg=p["text_primary"],
            insertbackground=p["accent"],
            selectbackground=p["bg_table_sel"],
            selectforeground=p["text_primary"],
            relief="flat",
            bd=0,
            highlightthickness=0,
            font=("Consolas", 9) if mono else ("Segoe UI", 9),
        )
        entry.pack(fill="x", ipady=5, ipadx=6)
        entry.bind("<FocusIn>", lambda _e, w=wrap: w.set_colors(border=self._theme["accent"]), add="+")
        entry.bind("<FocusOut>", lambda _e, w=wrap: w.set_colors(border=self._theme["border_input"]), add="+")
        self._entry_wraps[key] = wrap
        self._entries[key] = entry
        return entry

    def _path_row(
        self,
        parent: tk.Frame,
        row: int,
        label: str,
        variable: tk.StringVar,
        command,
        button_text: str,
        key: str,
    ) -> tuple[tk.Entry, RoundedButton]:
        p = self._theme
        pad_y = (0, 6) if row == 0 else (0, 0)
        lbl = tk.Label(
            parent, text=label, bg=p["bg_card"], fg=p["text_secondary"], font=("Segoe UI", 9, "bold"), width=13, anchor="w"
        )
        lbl.grid(row=row, column=0, sticky="w", padx=(0, 8), pady=pad_y)
        self._field_labels.append(lbl)
        entry = self._styled_entry(parent, variable, key, mono=False)
        self._entry_wraps[key].grid(row=row, column=1, sticky="ew", padx=(0, 10), pady=pad_y)
        btn = RoundedButton(
            parent,
            text=button_text,
            command=command,
            bg_outer=p["bg_card"],
            fill=p["bg_btn"],
            hover_fill=p["bg_btn_hover"],
            press_fill=p["bg_btn_pressed"],
            disabled_fill=p["bg_btn_disabled"],
            fg=p["text_primary"],
            disabled_fg=p["text_disabled"],
            border=p["border_btn"],
            radius=9,
            pad_x=14,
            min_width=152,
            height=34,
        )
        btn.grid(row=row, column=2, sticky="ew", pady=pad_y)
        parent.columnconfigure(1, weight=1)
        return entry, btn

    def _span_field(
        self,
        parent: tk.Frame,
        col: int,
        label: str,
        variable: tk.StringVar,
        key: str,
        padx: tuple[int, int],
    ) -> tk.Entry:
        p = self._theme
        lbl = tk.Label(parent, text=label, bg=p["bg_card"], fg=p["text_secondary"], font=("Segoe UI", 9, "bold"))
        lbl.grid(row=0, column=col, sticky="w", padx=padx)
        self._field_labels.append(lbl)
        entry = self._styled_entry(parent, variable, key, mono=(key != "time_base"))
        self._entry_wraps[key].grid(row=1, column=col, sticky="ew", padx=padx, pady=(3, 0))
        return entry

    # --- Theme toggling (Dark <-> Light) ---
    def _toggle_theme(self) -> None:
        self.theme_mode = "light" if self.theme_mode == "dark" else "dark"
        self._theme = THEMES[self.theme_mode]
        is_dark = self._theme["is_dark"]
        self._apply_theme()
        self.theme_toggle.update_state(is_dark, self._theme)
        self.theme_lbl.configure(text="Dark" if is_dark else "Light")
        _apply_windows_titlebar_theme(self, is_dark=is_dark)

    def _apply_theme(self) -> None:
        p = self._theme
        self.configure(bg=p["bg_canvas"])
        self._configure_styles()

        # Header & footer
        for w in (self.header, self.header_inner, self.left_head, self.title_stack):
            w.configure(bg=p["bg_header"])
        self.eyebrow_lbl.configure(bg=p["bg_header"], fg=p["accent"])
        self.title_lbl.configure(bg=p["bg_header"], fg=p["text_primary"])
        self.subtitle_lbl.configure(bg=p["bg_header"], fg=p["text_secondary"])
        self._draw_badge()

        for w in (self.footer_wrap, self.footer, self.footer_controls, self.footer_status):
            w.configure(bg=p["bg_header"])
        self.footer_status_lbl.configure(bg=p["bg_header"], fg=p["text_primary"])
        self.footer_disclaimer.configure(bg=p["bg_header"], fg=p["text_muted"])
        self.footer_version.configure(bg=p["bg_header"], fg=p["text_muted"])
        self.theme_lbl.configure(bg=p["bg_header"], fg=p["text_secondary"])
        self._draw_help_button()

        for d in self._section_dividers:
            d.configure(bg=p["border"])

        self.outer.configure(bg=p["bg_canvas"])
        self.actions.configure(bg=p["bg_canvas"])

        # Cards
        for card, head, title_lbl, dot, step in self._cards:
            card.set_colors(bg_outer=p["bg_canvas"], fill=p["bg_card"], border=p["border"])
            head.configure(bg=p["bg_card"])
            title_lbl.configure(bg=p["bg_card"], fg=p["text_primary"])
            dot.delete("all")
            dot.configure(bg=p["bg_card"])
            dot.create_oval(1, 1, 19, 19, fill=p["accent"], outline="")
            dot.create_text(10, 10, text=str(step), fill=p["accent_ink"], font=("Segoe UI", 8, "bold"))
            for child in card.inner.winfo_children():
                if isinstance(child, tk.Frame) and child not in self._section_dividers and child != head:
                    child.configure(bg=p["bg_card"])

        for lbl in self._field_labels:
            lbl.configure(bg=p["bg_card"], fg=p["text_secondary"])

        # Entries
        for key, wrap in self._entry_wraps.items():
            wrap.set_colors(bg_outer=p["bg_card"], fill=p["bg_input"], border=p["border_input"])
            self._entries[key].configure(
                bg=p["bg_input"],
                fg=p["text_primary"],
                insertbackground=p["accent"],
                selectbackground=p["bg_table_sel"],
                selectforeground=p["text_primary"],
            )

        # Rounded buttons
        self.run_button.set_theme_colors(p["bg_canvas"], p["accent"], p["accent_hover"], p["accent_pressed"], p["bg_btn_disabled"], p["accent_ink"], p["text_disabled"], p["accent"])
        for btn in (self.save_button, self.copy_button):
            btn.set_theme_colors(p["bg_canvas"], p["bg_btn"], p["bg_btn_hover"], p["bg_btn_pressed"], p["bg_btn_disabled"], p["text_primary"], p["text_disabled"], p["border_btn"])
        self.clear_button.set_theme_colors(p["bg_canvas"], p["bg_ghost"], p["bg_ghost_hover"], p["bg_btn_pressed"], p["bg_btn_disabled"], p["text_secondary"], p["text_disabled"], p["border"])
        for btn in (self.folder_btn, self.manifest_btn):
            btn.set_theme_colors(p["bg_card"], p["bg_btn"], p["bg_btn_hover"], p["bg_btn_pressed"], p["bg_btn_disabled"], p["text_primary"], p["text_disabled"], p["border_btn"])

        # Findings section
        self.chips_bar.configure(bg=p["bg_card"])
        self.table_wrap.set_colors(bg_outer=p["bg_card"], fill=p["bg_table"], border=p["border"])
        self.empty_state.configure(bg=p["bg_table"], fg=p["text_secondary"])
        self.sort_hint.configure(bg=p["bg_card"], fg=p["text_muted"])
        self._apply_tree_tags()
        self._reapply_status_colors(animate=False)
        if self.receipt is not None:
            self._rebuild_chips(self.receipt["findings"])

    def _status_colors(self, state: str) -> tuple[str, str, str, str, str]:
        p = self._theme
        colors = {
            "ready": (p["ready_bg"], p["ready_border"], p["ready_text"], p["ready_dot"], "●"),
            "review": (p["review_bg"], p["review_border"], p["review_text"], p["review_dot"], "▲"),
            "clear": (p["clear_bg"], p["clear_border"], p["clear_text"], p["clear_dot"], "✓"),
            "error": (p["error_bg"], p["error_border"], p["error_text"], p["error_dot"], "✕"),
        }
        return colors[state]

    def _reapply_status_colors(self, animate: bool = True) -> None:
        p = self._theme
        bg, border, text_col, dot_col, glyph = self._status_colors(self.status_state)
        self.banner_dot.configure(text=glyph, fg=dot_col)
        self.banner_title.configure(fg=text_col)
        self.banner_meta.configure(fg=p["text_secondary"])
        if self._banner_anim_id is not None:
            self.after_cancel(self._banner_anim_id)
            self._banner_anim_id = None
        if not animate:
            self.banner_wrap.set_colors(bg_outer=p["bg_card"], fill=bg, border=border)
            self.banner_row.configure(bg=bg)
            self.banner_dot.configure(bg=bg)
            self.banner_title.configure(bg=bg)
            self.banner_meta.configure(bg=bg)
            return
        start_bg = self.banner_row.cget("bg")
        steps = 8

        def step(i: int = 1) -> None:
            t = i / steps
            eased = 1 - (1 - t) ** 3
            c = _lerp_color(start_bg, bg, eased)
            self.banner_wrap.set_colors(bg_outer=p["bg_card"], fill=c, border=border)
            self.banner_row.configure(bg=c)
            self.banner_dot.configure(bg=c)
            self.banner_title.configure(bg=c)
            self.banner_meta.configure(bg=c)
            if i < steps:
                self._banner_anim_id = self.after(18, lambda: step(i + 1))
            else:
                self._banner_anim_id = None

        step(1)

    def _set_status_state(self, state: str, banner_title: str, banner_meta: str, animate: bool = True) -> None:
        self.status_state = state
        self.banner_title.configure(text=banner_title)
        self.banner_meta.configure(text=banner_meta)
        self._reapply_status_colors(animate=animate)

    def _show_empty_state(self, text: str) -> None:
        self.empty_state.configure(text=text)
        if self.tree.get_children():
            self.empty_state.place_forget()
        else:
            self.empty_state.place(relx=0.5, rely=0.5, anchor="center")

    def _rebuild_chips(self, findings: list[dict[str, str]]) -> None:
        p = self._theme
        for child in self.chips_bar.winfo_children():
            child.destroy()
        self._filter_buttons.clear()
        if not findings:
            self.chips_bar.pack_forget()
            return
        self.chips_bar.pack(fill="x", pady=(0, 6), before=self.table_wrap)
        counts = Counter(item["code"] for item in findings)
        items = [("ALL", f"All ({len(findings)})")] + [
            (code, f"{FINDING_LABELS.get(code, code)} ({counts[code]})")
            for code in sorted(counts)
        ]
        for code, label in items:
            active = code == self.active_filter
            btn = tk.Button(
                self.chips_bar,
                text=label,
                command=lambda c=code: self._set_filter(c),
                bg=p["bg_table_sel"] if active else p["bg_input"],
                fg=p["text_primary"] if active else p["text_secondary"],
                activebackground=p["bg_btn_hover"],
                activeforeground=p["text_primary"],
                highlightbackground=p["teal"] if active else p["border"],
                highlightcolor=p["accent"],
                highlightthickness=1,
                relief="flat",
                bd=0,
                padx=10,
                pady=4,
                font=("Segoe UI", 8, "bold" if active else "normal"),
                cursor="hand2",
            )
            btn.pack(side="left", padx=(0, 6))
            self._filter_buttons[code] = btn

    def _set_filter(self, code: str) -> None:
        self.active_filter = code
        if self.receipt is None:
            return
        self._rebuild_chips(self.receipt["findings"])
        self._populate_tree(self.receipt["findings"])

    def _sort_by(self, col: str) -> None:
        """Cycle column sorting: Latest (Default) -> A->Z -> Z->A -> Latest (Default)."""
        if self.sort_col == col:
            idx = SORT_MODES.index(self.sort_mode)
            self.sort_mode = SORT_MODES[(idx + 1) % len(SORT_MODES)]
        else:
            self.sort_col = col
            self.sort_mode = "latest"
        self._update_heading_indicators()
        if self.receipt is not None:
            self._populate_tree(self.receipt["findings"])

    def _update_heading_indicators(self) -> None:
        indicators = {"latest": "  • Latest", "asc": "  ▲ A→Z", "desc": "  ▼ Z→A"}
        for key, title in self._column_titles.items():
            suffix = indicators[self.sort_mode] if key == self.sort_col else ""
            self.tree.heading(key, text=title + suffix)

    def _populate_tree(self, findings: list[dict[str, str]]) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)
        visible = findings if self.active_filter == "ALL" else [f for f in findings if f["code"] == self.active_filter]
        if self.sort_mode == "latest":
            # Latest timestamp first (top to bottom), deterministic tie-break by receipt order
            ordered = sorted(
                visible,
                key=lambda item: (item.get("captured_at", ""), item["code"], item.get("file_name", "").casefold(), item.get("capture_id", "").casefold()),
                reverse=True,
            )
        else:
            key_map = {
                "code": lambda item: (item["code"], item.get("file_name", "").casefold(), item.get("capture_id", "").casefold(), item.get("captured_at", "")),
                "file": lambda item: (item.get("file_name", "").casefold(), item["code"], item.get("capture_id", "").casefold()),
                "capture": lambda item: (item.get("capture_id", "").casefold(), item["code"], item.get("file_name", "").casefold()),
                "time": lambda item: (item.get("captured_at", ""), item["code"], item.get("file_name", "").casefold()),
            }
            ordered = sorted(visible, key=key_map[self.sort_col], reverse=(self.sort_mode == "desc"))

        for idx, finding in enumerate(ordered):
            stripe = "odd" if idx % 2 else "even"
            cat = _category_tag(finding["code"])
            self.tree.insert(
                "",
                "end",
                values=(
                    finding["code"],
                    finding.get("file_name", ""),
                    finding.get("capture_id", ""),
                    finding.get("captured_at", ""),
                ),
                tags=(stripe, cat),
            )
        if not findings:
            self._show_empty_state("No findings in this check.")
        elif not visible:
            self._show_empty_state("No findings match the selected filter.")
        else:
            self._show_empty_state("")

    # --- Linear animated Help Tour ---
    def _tour_steps(self) -> list[tuple[tk.Widget, str, str]]:
        return [
            (
                self._entry_wraps["folder"],
                "1. Capture folder",
                "Select the folder containing your direct-child .jpg or .jpeg photos. Shortcut: Alt+F.",
            ),
            (
                self._entry_wraps["manifest"],
                "2. Manifest file",
                "Choose a CSV or JSON manifest with capture_id, file_name, captured_at, and time_base. Shortcut: Alt+M.",
            ),
            (
                self.span_card,
                "3. Observation span",
                "Enter ISO 8601 start & end times (with Z or UTC offset) and the exact time-base label. Bounds are inclusive.",
            ),
            (
                self.run_button,
                "4. Run local check",
                "Compare manifest entries against the folder to find missing files, duplicates, and timestamp issues. Shortcut: Alt+R or Ctrl+Enter.",
            ),
            (
                self.save_button,
                "5. Save & Copy receipt",
                "Save a deterministic JSON receipt outside your source folder (Alt+S), or copy the JSON directly to your clipboard.",
            ),
            (
                self.table_wrap,
                "6. Findings & Sorting",
                "Click any column header to cycle sorting: Latest (Default) → A→Z → Z→A. Click filter chips above the table to narrow issues.",
            ),
            (
                self.footer_controls,
                "7. Help & Theme",
                "Click ? anytime to replay this guide, or switch between Dark and Light mode beside it. Press Esc anytime to exit.",
            ),
        ]

    def _start_help_tour(self) -> None:
        if self._tour_active:
            self._advance_help_tour()
            return
        self._tour_active = True
        self._tour_step = 0
        self._tour_pulse_phase = 0.0
        self._show_tour_step()

    def _advance_help_tour(self, _event=None) -> None:
        if not self._tour_active:
            return
        self._tour_step += 1
        if self._tour_step >= len(self._tour_steps()):
            self._end_help_tour()
            return
        self._tour_pulse_phase = 0.0
        self._show_tour_step()

    def _end_help_tour(self) -> None:
        self._tour_active = False
        if self._tour_anim_id is not None:
            self.after_cancel(self._tour_anim_id)
            self._tour_anim_id = None
        if self._tour_overlay is not None:
            self._tour_overlay.destroy()
            self._tour_overlay = None
        if self._tour_callout is not None:
            self._tour_callout.destroy()
            self._tour_callout = None
        self.folder_entry.focus_set()

    def _widget_bbox(self, widget: tk.Widget) -> tuple[int, int, int, int]:
        self.update_idletasks()
        ox, oy = self.winfo_rootx(), self.winfo_rooty()
        x1 = widget.winfo_rootx() - ox
        y1 = widget.winfo_rooty() - oy
        x2 = x1 + widget.winfo_width()
        y2 = y1 + widget.winfo_height()
        return x1, y1, x2, y2

    def _show_tour_step(self) -> None:
        if self._tour_anim_id is not None:
            self.after_cancel(self._tour_anim_id)
            self._tour_anim_id = None
        if self._tour_overlay is not None:
            self._tour_overlay.destroy()
        if self._tour_callout is not None:
            self._tour_callout.destroy()

        p = self._theme
        steps = self._tour_steps()
        widget, title, desc = steps[self._tour_step]
        win_w = max(100, self.winfo_width())
        win_h = max(100, self.winfo_height())
        x1, y1, x2, y2 = self._widget_bbox(widget)

        # Transparent-feel highlight ring placed around the target widget (4 slim edge strips + animated pulse)
        self._tour_overlay = tk.Canvas(self, width=win_w, height=win_h, highlightthickness=0, bd=0, bg=p["bg_canvas"])
        # Instead of covering the whole app with opaque color, frame the target with a crisp pulsing rounded card
        ring_pad = 5
        rx1 = max(2, x1 - ring_pad)
        ry1 = max(2, y1 - ring_pad)
        rx2 = min(win_w - 2, x2 + ring_pad)
        ry2 = min(win_h - 2, y2 + ring_pad)
        self._tour_overlay.destroy()
        self._tour_overlay = None

        # Use a crisp floating rounded callout card (click anywhere on card to advance rapidly!)
        callout = tk.Frame(
            self,
            bg=p["callout_bg"],
            highlightbackground=p["callout_border"],
            highlightthickness=2,
            padx=16,
            pady=12,
            cursor="hand2",
        )
        self._tour_callout = callout

        head = tk.Frame(callout, bg=p["callout_bg"])
        head.pack(fill="x")
        lbl_step = tk.Label(
            head,
            text=f"STEP {self._tour_step + 1} OF {len(steps)}",
            bg=p["callout_bg"],
            fg=p["accent"],
            font=("Segoe UI", 8, "bold"),
        )
        lbl_step.pack(side="left")
        lbl_esc = tk.Label(
            head,
            text="Click to continue  ·  Esc to exit",
            bg=p["callout_bg"],
            fg=p["text_muted"],
            font=("Segoe UI", 8),
        )
        lbl_esc.pack(side="right", padx=(16, 0))

        lbl_title = tk.Label(callout, text=title, bg=p["callout_bg"], fg=p["text_primary"], font=("Segoe UI", 11, "bold"))
        lbl_title.pack(anchor="w", pady=(5, 2))
        lbl_desc = tk.Label(
            callout,
            text=desc,
            bg=p["callout_bg"],
            fg=p["text_secondary"],
            font=("Segoe UI", 9),
            justify="left",
            wraplength=360,
        )
        lbl_desc.pack(anchor="w")

        # Progress dots
        dots_row = tk.Frame(callout, bg=p["callout_bg"])
        dots_row.pack(fill="x", pady=(8, 0))
        for i in range(len(steps)):
            dot_col = p["accent"] if i == self._tour_step else (p["teal"] if i < self._tour_step else p["border"])
            tk.Label(dots_row, text="●", bg=p["callout_bg"], fg=dot_col, font=("Segoe UI", 8)).pack(side="left", padx=(0, 4))
        next_txt = "Finish ✓" if self._tour_step == len(steps) - 1 else "Next →"
        lbl_next = tk.Label(dots_row, text=next_txt, bg=p["callout_bg"], fg=p["accent"], font=("Segoe UI", 9, "bold"))
        lbl_next.pack(side="right")

        for w in (callout, head, lbl_step, lbl_esc, lbl_title, lbl_desc, dots_row, lbl_next):
            w.bind("<Button-1>", self._advance_help_tour)

        # Position callout smoothly near target (below if space, else above)
        callout.update_idletasks()
        cw = callout.winfo_reqwidth()
        ch = callout.winfo_reqheight()
        cx = max(16, min(x1, win_w - cw - 16))
        if y2 + ch + 20 < win_h:
            target_y = y2 + 12
        else:
            target_y = max(16, y1 - ch - 12)
        start_y = target_y + 12

        # Soft pulsing highlight border on target widget when it is a RoundedFrame
        self._highlight_tour_target(widget, True)

        anim_frames = 8

        def ease_in(i: int = 1) -> None:
            if not self._tour_active or self._tour_callout is not callout:
                return
            t = i / anim_frames
            eased = 1 - (1 - t) ** 3
            cy = int(start_y + (target_y - start_y) * eased)
            callout.place(x=cx, y=cy)
            if i < anim_frames:
                self._tour_anim_id = self.after(16, lambda: ease_in(i + 1))
            else:
                self._tour_anim_id = None

        ease_in(1)

    def _highlight_tour_target(self, widget: tk.Widget, active: bool) -> None:
        # Clean previous highlights
        p = self._theme
        for wrap in self._entry_wraps.values():
            wrap.set_colors(border=p["border_input"])
        for card, *_ in self._cards:
            card.set_colors(border=p["border"])
        self.table_wrap.set_colors(border=p["border"])
        if active and isinstance(widget, RoundedFrame):
            widget.set_colors(border=p["accent"])

    # --- Actions & Validation ---
    def _reset_entry_borders(self) -> None:
        for wrap in self._entry_wraps.values():
            wrap.set_colors(border=self._theme["border_input"])

    def _highlight_error_field(self, message: str) -> None:
        lower = message.casefold()
        target_key = None
        if "folder" in lower:
            target_key = "folder"
        elif "manifest" in lower or "csv" in lower or "json" in lower or "record" in lower:
            target_key = "manifest"
        elif "start" in lower:
            target_key = "start"
        elif "end" in lower:
            target_key = "end"
        elif "time base" in lower:
            target_key = "time_base"
        if target_key and target_key in self._entry_wraps:
            self._entry_wraps[target_key].set_colors(border=self._theme["error_border"])

    def _choose_folder(self) -> None:
        selected = filedialog.askdirectory(title="Select the capture folder")
        if selected:
            self.folder_var.set(selected)
            self._entry_wraps["folder"].set_colors(border=self._theme["border_input"])

    def _choose_manifest(self) -> None:
        selected = filedialog.askopenfilename(
            title="Select the normalized manifest",
            filetypes=(("CSV or JSON manifest", "*.csv *.json"), ("All files", "*.*")),
        )
        if selected:
            self.manifest_var.set(selected)
            self._entry_wraps["manifest"].set_colors(border=self._theme["border_input"])

    def _clear_all(self) -> None:
        self.folder_var.set("")
        self.manifest_var.set("")
        self.start_var.set("")
        self.end_var.set("")
        self.time_base_var.set("UTC")
        self.receipt = None
        self.checked_folder = None
        self.checked_manifest = None
        self.active_filter = "ALL"
        self.sort_col = "code"
        self.sort_mode = "latest"
        for key, title in self._column_titles.items():
            self.tree.heading(key, text=title)
        self._reset_entry_borders()
        self.save_button.configure(state="disabled")
        self.copy_button.configure(state="disabled")
        for item in self.tree.get_children():
            self.tree.delete(item)
        self._rebuild_chips([])
        self._set_status_state("ready", "Awaiting local check", "")
        self._show_empty_state("Run a local check to see findings.")
        self.status_var.set("Ready to check.")
        self.folder_entry.focus_set()

    def _run_check(self) -> None:
        self._reset_entry_borders()
        try:
            raw_folder = self.folder_var.get().strip()
            raw_manifest = self.manifest_var.get().strip()
            if not raw_folder:
                raise ValueError("Capture folder is empty. Select an existing folder and run the check again.")
            if not raw_manifest:
                raise ValueError("Manifest file is empty. Select an existing CSV or JSON file and run the check again.")
            folder_path = Path(raw_folder)
            manifest_path = Path(raw_manifest)
            receipt = inspect(folder_path, manifest_path, self.start_var.get(), self.end_var.get(), self.time_base_var.get())
        except (ValueError, OSError, json.JSONDecodeError) as exc:
            self.receipt = None
            self.checked_folder = None
            self.checked_manifest = None
            self.active_filter = "ALL"
            self.save_button.configure(state="disabled")
            self.copy_button.configure(state="disabled")
            for item in self.tree.get_children():
                self.tree.delete(item)
            self._rebuild_chips([])
            self._show_empty_state("Correct the inputs, then run the check again.")
            self._highlight_error_field(str(exc))
            self._set_status_state("error", "Check could not run", "No receipt created.")
            self.status_var.set("No receipt created. Correct the input and run the check again.")
            messagebox.showerror("Check could not run", str(exc), parent=self)
            return

        self.receipt = receipt
        self.checked_folder = folder_path.expanduser().resolve()
        self.checked_manifest = manifest_path.expanduser().resolve()
        self.active_filter = "ALL"
        findings = receipt["findings"]
        meta = f"{receipt['inputs']['record_count']} record(s)  ·  {receipt['inputs']['jpeg_count']} JPEG(s)  ·  {len(findings)} finding(s)"
        if findings:
            self._set_status_state("review", "REVIEW_REQUIRED — Items need inspection", meta)
        else:
            self._set_status_state("clear", "NO_LOCAL_FINDINGS — Supported local checks clear", meta)
        self._rebuild_chips(findings)
        self._update_heading_indicators()
        self._populate_tree(findings)
        self.status_var.set(f"{receipt['status']} · {len(findings)} finding(s) · {receipt['inputs']['record_count']} record(s)")
        self.save_button.configure(state="normal")
        self.copy_button.configure(state="normal")

    def _copy_receipt(self) -> None:
        if self.receipt is None:
            return
        payload = receipt_bytes(self.receipt).decode("utf-8")
        self.clipboard_clear()
        self.clipboard_append(payload)
        self.update_idletasks()
        self.status_var.set("Deterministic JSON receipt copied to clipboard.")

    def _save_receipt(self) -> None:
        if self.receipt is None:
            return
        protected_folders = set()
        protected_files = set()
        if self.checked_folder is not None:
            protected_folders.add(self.checked_folder)
        if self.checked_manifest is not None:
            protected_files.add(self.checked_manifest)
        if self.folder_var.get().strip():
            protected_folders.add(Path(self.folder_var.get().strip()).expanduser().resolve())
        if self.manifest_var.get().strip():
            protected_files.add(Path(self.manifest_var.get().strip()).expanduser().resolve())

        target_text = filedialog.asksaveasfilename(
            title="Save local JSON receipt",
            defaultextension=".json",
            filetypes=(("JSON receipt", "*.json"),),
            initialfile="survey-capture-receipt.json",
        )
        if not target_text:
            return
        target = Path(target_text).expanduser().resolve()
        in_protected_folder = any(target != folder and folder in target.parents for folder in protected_folders)
        if target in protected_files or in_protected_folder:
            messagebox.showerror(
                "Receipt not saved",
                "Choose a destination outside the manifest and capture folder so source inputs remain unchanged.",
                parent=self,
            )
            return
        if target.exists() and not messagebox.askyesno(
            "Replace receipt?", "This output file exists. Replace it with the current receipt?", parent=self
        ):
            return
        try:
            target.write_bytes(receipt_bytes(self.receipt))
        except OSError as exc:
            messagebox.showerror(
                "Receipt not saved",
                f"Could not write the receipt. Choose a writable destination.\n\n{exc}",
                parent=self,
            )
            return
        self.status_var.set(f"Receipt saved: {target}")
        messagebox.showinfo("Receipt saved", f"Local receipt saved to:\n{target}", parent=self)


def main() -> None:
    app = SurveyCaptureApp()
    app.mainloop()


if __name__ == "__main__":
    main()
