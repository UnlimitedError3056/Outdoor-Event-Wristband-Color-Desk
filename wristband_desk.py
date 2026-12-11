"""
Outdoor Event Wristband Color Desk
A standalone Tkinter GUI for managing attendee group wristband color assignments.
"""

import tkinter as tk
from tkinter import ttk, messagebox, colorchooser, filedialog
import json
import os
from datetime import datetime


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

APP_TITLE = "Outdoor Event Wristband Color Desk"
APP_WIDTH = 980
APP_HEIGHT = 680

FONT_TITLE  = ("Segoe UI", 18, "bold")
FONT_HEADER = ("Segoe UI", 10, "bold")
FONT_BODY   = ("Segoe UI", 10)
FONT_SMALL  = ("Segoe UI", 9)
FONT_MONO   = ("Consolas", 10)

CLR_BG        = "#F4F5F7"
CLR_SURFACE   = "#FFFFFF"
CLR_BORDER    = "#DDE1E7"
CLR_ACCENT    = "#1A73E8"
CLR_ACCENT_H  = "#1558B0"
CLR_DANGER    = "#D93025"
CLR_DANGER_H  = "#A50E0E"
CLR_SUCCESS   = "#1E8E3E"
CLR_SUCCESS_H = "#145A2B"
CLR_TEXT      = "#202124"
CLR_MUTED     = "#5F6368"
CLR_HEADER_BG = "#E8F0FE"

PRESET_COLORS = [
    ("Red",    "#E53935"),
    ("Orange", "#FB8C00"),
    ("Yellow", "#FDD835"),
    ("Green",  "#43A047"),
    ("Teal",   "#00897B"),
    ("Blue",   "#1E88E5"),
    ("Purple", "#8E24AA"),
    ("Pink",   "#D81B60"),
    ("White",  "#F5F5F5"),
    ("Black",  "#212121"),
    ("Custom", None),
]

DEFAULT_GROUPS = [
    ("VIP",              "#8E24AA"),
    ("General Admission","#1E88E5"),
    ("Volunteers",       "#43A047"),
    ("Staff",            "#FB8C00"),
]


# ---------------------------------------------------------------------------
# Helper widgets
# ---------------------------------------------------------------------------

class StyledButton(tk.Button):
    """Flat, color-aware button with hover feedback."""

    def __init__(self, parent, text, command=None,
                 bg=CLR_ACCENT, fg="#FFFFFF",
                 hover_bg=CLR_ACCENT_H, **kwargs):
        super().__init__(
            parent, text=text, command=command,
            bg=bg, fg=fg, activebackground=hover_bg, activeforeground=fg,
            font=FONT_BODY, relief="flat", bd=0,
            padx=14, pady=6, cursor="hand2", **kwargs
        )
        self._bg = bg
        self._hover_bg = hover_bg
        self.bind("<Enter>", lambda _: self.config(bg=self._hover_bg))
        self.bind("<Leave>", lambda _: self.config(bg=self._bg))


class ColorSwatch(tk.Frame):
    """Small square that displays a color with an optional label below it."""

    def __init__(self, parent, color="#FFFFFF", size=22, **kwargs):
        super().__init__(parent, width=size, height=size,
                         bg=color, relief="solid", bd=1,
                         highlightbackground=CLR_BORDER,
                         highlightthickness=1, **kwargs)
        self.pack_propagate(False)

    def set_color(self, color):
        self.config(bg=color)


# ---------------------------------------------------------------------------
# Group Row model
# ---------------------------------------------------------------------------

class GroupRow:
    """Encapsulates one attendee-group row in the table."""

    _id_counter = 0

    def __init__(self, name="", color="#1E88E5", headcount=0):
        GroupRow._id_counter += 1
        self.row_id    = GroupRow._id_counter
        self.name_var  = tk.StringVar(value=name)
        self.color_var = tk.StringVar(value=color)
        self.count_var = tk.IntVar(value=headcount)

    def to_dict(self):
        return {
            "name":      self.name_var.get(),
            "color":     self.color_var.get(),
            "headcount": self.count_var.get(),
        }

    @classmethod
    def from_dict(cls, d):
        return cls(
            name=d.get("name", ""),
            color=d.get("color", "#1E88E5"),
            headcount=d.get("headcount", 0),
        )


# ---------------------------------------------------------------------------
# Main Application
# ---------------------------------------------------------------------------

class WristbandDeskApp(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry(f"{APP_WIDTH}x{APP_HEIGHT}")
        self.minsize(820, 560)
        self.configure(bg=CLR_BG)
        self.resizable(True, True)

        self._rows: list[GroupRow] = []
        self._row_widgets: dict[int, dict] = {}   # row_id -> widget references
        self._selected_row_id: int | None = None

        self._build_ui()
        self._load_default_groups()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self):
        self._build_header()
        content = tk.Frame(self, bg=CLR_BG)
        content.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        content.columnconfigure(0, weight=3)
        content.columnconfigure(1, weight=1)
        content.rowconfigure(0, weight=1)

        self._build_group_panel(content)
        self._build_totals_panel(content)

    def _build_header(self):
        bar = tk.Frame(self, bg=CLR_ACCENT, height=54)
        bar.pack(fill="x")
        bar.pack_propagate(False)

        tk.Label(
            bar, text="🎪  " + APP_TITLE,
            font=FONT_TITLE, bg=CLR_ACCENT, fg="#FFFFFF"
        ).pack(side="left", padx=20, pady=10)

        ts = tk.Label(bar, text="", font=FONT_SMALL, bg=CLR_ACCENT, fg="#C5D8FB")
        ts.pack(side="right", padx=20)
        self._header_ts = ts
        self._tick_clock()

    def _tick_clock(self):
        self._header_ts.config(text=datetime.now().strftime("%a %d %b %Y  %H:%M:%S"))
        self.after(1000, self._tick_clock)

    # ---- Group panel (left) ----

    def _build_group_panel(self, parent):
        frame = tk.Frame(parent, bg=CLR_SURFACE, relief="flat",
                         highlightbackground=CLR_BORDER, highlightthickness=1)
        frame.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=8)
        frame.rowconfigure(1, weight=1)
        frame.columnconfigure(0, weight=1)

        # Section title
        hdr = tk.Frame(frame, bg=CLR_HEADER_BG)
        hdr.grid(row=0, column=0, sticky="ew")
        tk.Label(hdr, text="Group Wristband Assignments",
                 font=FONT_HEADER, bg=CLR_HEADER_BG, fg=CLR_TEXT,
                 padx=12, pady=8).pack(side="left")

        # Table area with scroll
        table_container = tk.Frame(frame, bg=CLR_SURFACE)
        table_container.grid(row=1, column=0, sticky="nsew")
        table_container.rowconfigure(0, weight=1)
        table_container.columnconfigure(0, weight=1)

        canvas = tk.Canvas(table_container, bg=CLR_SURFACE,
                           highlightthickness=0, bd=0)
        scrollbar = ttk.Scrollbar(table_container, orient="vertical",
                                   command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")

        self._table_frame = tk.Frame(canvas, bg=CLR_SURFACE)
        self._table_window = canvas.create_window((0, 0), window=self._table_frame,
                                                   anchor="nw")
        self._canvas = canvas

        self._table_frame.bind("<Configure>", self._on_table_resize)
        canvas.bind("<Configure>", self._on_canvas_resize)

        # Mouse-wheel scroll
        canvas.bind("<Enter>", lambda _: canvas.bind_all("<MouseWheel>", self._on_mousewheel))
        canvas.bind("<Leave>", lambda _: canvas.unbind_all("<MouseWheel>"))

        self._build_table_header()

        # Toolbar
        self._build_toolbar(frame)

    def _on_table_resize(self, event):
        self._canvas.configure(scrollregion=self._canvas.bbox("all"))

    def _on_canvas_resize(self, event):
        self._canvas.itemconfig(self._table_window, width=event.width)

    def _on_mousewheel(self, event):
        self._canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _build_table_header(self):
        hdr = tk.Frame(self._table_frame, bg=CLR_HEADER_BG)
        hdr.pack(fill="x")

        headers = [
            ("#", 4),
            ("Group Name", 26),
            ("Wristband Color", 18),
            ("Swatch", 7),
            ("Headcount", 12),
        ]
        for label, w in headers:
            tk.Label(hdr, text=label, font=FONT_HEADER,
                     bg=CLR_HEADER_BG, fg=CLR_MUTED,
                     width=w, anchor="w", padx=6, pady=6).pack(side="left")

        sep = tk.Frame(self._table_frame, bg=CLR_BORDER, height=1)
        sep.pack(fill="x")

    def _build_toolbar(self, parent):
        bar = tk.Frame(parent, bg=CLR_BG, pady=8)
        bar.grid(row=2, column=0, sticky="ew", padx=8, pady=(4, 8))

        StyledButton(bar, "＋  Add Group", command=self._add_group_row,
                     bg=CLR_ACCENT, hover_bg=CLR_ACCENT_H).pack(side="left", padx=(0, 6))

        StyledButton(bar, "🗑  Delete Selected", command=self._delete_selected,
                     bg=CLR_DANGER, hover_bg=CLR_DANGER_H).pack(side="left", padx=(0, 6))

        StyledButton(bar, "↺  Reset Totals", command=self._reset_totals,
                     bg=CLR_MUTED, hover_bg="#3C4043").pack(side="left", padx=(0, 6))

        StyledButton(bar, "💾  Export Summary", command=self._export_summary,
                     bg=CLR_SUCCESS, hover_bg=CLR_SUCCESS_H).pack(side="right")

    # ---- Totals panel (right) ----

    def _build_totals_panel(self, parent):
        outer = tk.Frame(parent, bg=CLR_SURFACE, relief="flat",
                         highlightbackground=CLR_BORDER, highlightthickness=1)
        outer.grid(row=0, column=1, sticky="nsew", pady=8)
        outer.rowconfigure(1, weight=1)
        outer.columnconfigure(0, weight=1)

        hdr = tk.Frame(outer, bg=CLR_HEADER_BG)
        hdr.grid(row=0, column=0, sticky="ew")
        tk.Label(hdr, text="Totals Summary", font=FONT_HEADER,
                 bg=CLR_HEADER_BG, fg=CLR_TEXT, padx=12, pady=8).pack(side="left")

        scroll_outer = tk.Frame(outer, bg=CLR_SURFACE)
        scroll_outer.grid(row=1, column=0, sticky="nsew")
        scroll_outer.rowconfigure(0, weight=1)
        scroll_outer.columnconfigure(0, weight=1)

        t_canvas = tk.Canvas(scroll_outer, bg=CLR_SURFACE,
                             highlightthickness=0, bd=0)
        t_scroll = ttk.Scrollbar(scroll_outer, orient="vertical",
                                  command=t_canvas.yview)
        t_canvas.configure(yscrollcommand=t_scroll.set)
        t_canvas.grid(row=0, column=0, sticky="nsew")
        t_scroll.grid(row=0, column=1, sticky="ns")

        self._totals_frame = tk.Frame(t_canvas, bg=CLR_SURFACE)
        self._totals_window = t_canvas.create_window(
            (0, 0), window=self._totals_frame, anchor="nw")
        self._t_canvas = t_canvas

        self._totals_frame.bind("<Configure>",
            lambda _: t_canvas.configure(
                scrollregion=t_canvas.bbox("all")))
        t_canvas.bind("<Configure>",
            lambda e: t_canvas.itemconfig(self._totals_window, width=e.width))

        # Grand total footer
        footer = tk.Frame(outer, bg=CLR_HEADER_BG,
                          highlightbackground=CLR_BORDER, highlightthickness=1)
        footer.grid(row=2, column=0, sticky="ew")

        tk.Label(footer, text="Grand Total", font=FONT_HEADER,
                 bg=CLR_HEADER_BG, fg=CLR_TEXT, padx=12, pady=8).pack(side="left")
        self._grand_total_var = tk.StringVar(value="0")
        tk.Label(footer, textvariable=self._grand_total_var,
                 font=("Segoe UI", 14, "bold"),
                 bg=CLR_HEADER_BG, fg=CLR_ACCENT, padx=12).pack(side="right")

    # ------------------------------------------------------------------
    # Row management
    # ------------------------------------------------------------------

    def _load_default_groups(self):
        for name, color in DEFAULT_GROUPS:
            self._add_group_row(name=name, color=color)

    def _add_group_row(self, name="New Group", color="#1E88E5", headcount=0):
        row = GroupRow(name=name, color=color, headcount=headcount)
        self._rows.append(row)
        self._render_row(row)
        self._refresh_totals()

    def _render_row(self, row: GroupRow):
        idx = len(self._rows)
        bg = CLR_SURFACE if idx % 2 == 0 else "#F8F9FA"

        container = tk.Frame(self._table_frame, bg=bg, cursor="hand2")
        container.pack(fill="x")

        # Row number
        num_lbl = tk.Label(container, text=str(idx),
                           font=FONT_BODY, bg=bg, fg=CLR_MUTED,
                           width=4, anchor="w", padx=6, pady=7)
        num_lbl.pack(side="left")

        # Group name entry
        name_entry = tk.Entry(container, textvariable=row.name_var,
                              font=FONT_BODY, bd=0, bg=bg, fg=CLR_TEXT,
                              insertbackground=CLR_TEXT, width=26,
                              highlightthickness=1,
                              highlightbackground=CLR_BORDER,
                              highlightcolor=CLR_ACCENT)
        name_entry.pack(side="left", padx=(0, 8), pady=4)

        # Color dropdown
        color_names = [c[0] for c in PRESET_COLORS]
        color_var = tk.StringVar()
        # Determine initial label
        matched = next((c[0] for c in PRESET_COLORS
                        if c[1] == row.color_var.get()), "Custom")
        color_var.set(matched)

        color_menu = ttk.Combobox(container, textvariable=color_var,
                                  values=color_names, state="readonly",
                                  width=16, font=FONT_BODY)
        color_menu.pack(side="left", padx=(0, 8), pady=4)

        # Color swatch
        swatch = ColorSwatch(container, color=row.color_var.get(), size=24)
        swatch.pack(side="left", padx=(0, 12))

        # Headcount spinbox
        spin = tk.Spinbox(container, from_=0, to=99999,
                          textvariable=row.count_var,
                          font=FONT_BODY, width=10, bd=0,
                          highlightthickness=1,
                          highlightbackground=CLR_BORDER,
                          highlightcolor=CLR_ACCENT,
                          bg=bg, fg=CLR_TEXT,
                          buttonbackground=CLR_BG)
        spin.pack(side="left", padx=(0, 8), pady=4)

        sep = tk.Frame(self._table_frame, bg=CLR_BORDER, height=1)
        sep.pack(fill="x")

        # ---- Event bindings ----

        def on_color_change(*_):
            selected = color_var.get()
            if selected == "Custom":
                result = colorchooser.askcolor(
                    color=row.color_var.get(),
                    title="Pick a Custom Wristband Color"
                )
                if result and result[1]:
                    row.color_var.set(result[1])
                    swatch.set_color(result[1])
                else:
                    # Revert to previous preset if cancelled
                    prev = next((c[0] for c in PRESET_COLORS
                                 if c[1] == row.color_var.get()), "Custom")
                    color_var.set(prev)
            else:
                hex_val = next(c[1] for c in PRESET_COLORS if c[0] == selected)
                row.color_var.set(hex_val)
                swatch.set_color(hex_val)
            self._refresh_totals()

        color_menu.bind("<<ComboboxSelected>>", on_color_change)

        def on_count_change(*_):
            try:
                row.count_var.get()
            except tk.TclError:
                return  # field is mid-edit (empty); skip until valid
            self._refresh_totals()

        row.count_var.trace_add("write", on_count_change)

        def select_row(event=None):
            self._select_row(row.row_id)

        for widget in (container, num_lbl, name_entry, swatch):
            widget.bind("<Button-1>", select_row)

        # Store references for later manipulation
        self._row_widgets[row.row_id] = {
            "container": container,
            "separator": sep,
            "bg":        bg,
        }

    def _select_row(self, row_id: int):
        # Deselect old
        if self._selected_row_id and self._selected_row_id in self._row_widgets:
            info = self._row_widgets[self._selected_row_id]
            self._tint_row(info, info["bg"])

        self._selected_row_id = row_id
        if row_id in self._row_widgets:
            info = self._row_widgets[row_id]
            self._tint_row(info, CLR_HEADER_BG)

    def _tint_row(self, info: dict, color: str):
        container = info["container"]
        container.config(bg=color)
        for child in container.winfo_children():
            try:
                child.config(bg=color)
            except tk.TclError:
                pass  # some widgets (e.g. ttk) ignore bg

    def _delete_selected(self):
        if self._selected_row_id is None:
            messagebox.showinfo("No Selection",
                                "Click a row to select it, then press Delete.",
                                parent=self)
            return

        rid = self._selected_row_id
        # Confirm
        row = next((r for r in self._rows if r.row_id == rid), None)
        if row is None:
            return
        name = row.name_var.get() or "this group"
        if not messagebox.askyesno("Delete Row",
                                   f"Remove group '{name}'?", parent=self):
            return

        # Destroy widgets
        info = self._row_widgets.pop(rid)
        info["container"].destroy()
        info["separator"].destroy()

        self._rows = [r for r in self._rows if r.row_id != rid]
        self._selected_row_id = None

        self._renumber_rows()
        self._refresh_totals()

    def _renumber_rows(self):
        """Re-label the row-number column after a deletion."""
        visible = [r for r in self._rows if r.row_id in self._row_widgets]
        for idx, row in enumerate(visible, start=1):
            container = self._row_widgets[row.row_id]["container"]
            first_label = container.winfo_children()[0]
            if isinstance(first_label, tk.Label):
                first_label.config(text=str(idx))

    def _reset_totals(self):
        if not messagebox.askyesno("Reset Totals",
                                   "Set all headcounts to zero?",
                                   parent=self):
            return
        for row in self._rows:
            row.count_var.set(0)
        self._refresh_totals()

    # ------------------------------------------------------------------
    # Totals panel
    # ------------------------------------------------------------------

    def _refresh_totals(self):
        # Destroy old totals widgets
        for w in self._totals_frame.winfo_children():
            w.destroy()

        # Aggregate by color
        color_totals: dict[str, dict] = {}
        for row in self._rows:
            color = row.color_var.get()
            try:
                count = row.count_var.get()
            except tk.TclError:
                count = 0
            if color not in color_totals:
                color_totals[color] = {"names": [], "total": 0}
            color_totals[color]["names"].append(row.name_var.get())
            color_totals[color]["total"] += count

        grand_total = sum(v["total"] for v in color_totals.values())

        for color_hex, data in color_totals.items():
            row_frame = tk.Frame(self._totals_frame, bg=CLR_SURFACE, pady=4)
            row_frame.pack(fill="x", padx=8, pady=2)

            swatch = ColorSwatch(row_frame, color=color_hex, size=18)
            swatch.pack(side="left", padx=(0, 8))

            label_text = ", ".join(data["names"]) or color_hex
            tk.Label(row_frame, text=label_text, font=FONT_SMALL,
                     bg=CLR_SURFACE, fg=CLR_TEXT,
                     anchor="w", wraplength=140).pack(side="left", fill="x", expand=True)

            tk.Label(row_frame, text=str(data["total"]),
                     font=("Segoe UI", 11, "bold"),
                     bg=CLR_SURFACE, fg=CLR_ACCENT,
                     anchor="e", width=6).pack(side="right")

            pct = (data["total"] / grand_total * 100) if grand_total > 0 else 0
            tk.Label(row_frame, text=f"{pct:.1f}%",
                     font=FONT_SMALL, bg=CLR_SURFACE, fg=CLR_MUTED,
                     anchor="e", width=6).pack(side="right")

            # mini progress bar
            bar_bg = tk.Frame(self._totals_frame, bg=CLR_BORDER, height=4)
            bar_bg.pack(fill="x", padx=8)
            bar_bg.update_idletasks()
            bar_width = max(1, bar_bg.winfo_reqwidth())
            fill_w = int(bar_width * pct / 100)
            tk.Frame(bar_bg, bg=color_hex, height=4, width=fill_w).place(x=0, y=0)

        self._grand_total_var.set(str(grand_total))

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------

    def _export_summary(self):
        default_name = (
            "wristband_summary_"
            + datetime.now().strftime("%Y%m%d_%H%M%S")
            + ".json"
        )
        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            initialfile=default_name,
            title="Export Wristband Summary",
            parent=self,
        )
        if not path:
            return

        # Build color totals
        color_totals: dict[str, dict] = {}
        for row in self._rows:
            color = row.color_var.get()
            if color not in color_totals:
                color_totals[color] = {"groups": [], "total": 0}
            color_totals[color]["groups"].append(row.to_dict())
            color_totals[color]["total"] += row.count_var.get()

        payload = {
            "exported_at": datetime.now().isoformat(),
            "grand_total": sum(v["total"] for v in color_totals.values()),
            "groups": [r.to_dict() for r in self._rows],
            "color_summary": {
                color: {
                    "total": data["total"],
                    "groups": [g["name"] for g in data["groups"]],
                }
                for color, data in color_totals.items()
            },
        }

        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2, ensure_ascii=False)
            messagebox.showinfo("Export Successful",
                                f"Summary saved to:\n{path}", parent=self)
        except OSError as e:
            messagebox.showerror("Export Failed", str(e), parent=self)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    app = WristbandDeskApp()
    app.mainloop()
