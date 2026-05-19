import tkinter as tk
from tkinter import messagebox

try:
    from roulette import game_logic as gl
except ModuleNotFoundError:
    import game_logic as gl

# Modernes Casino-Farbschema
_BG = "#0c1b16"
_CARD = "#142923"
_PANEL = "#19352d"
_PANEL_ALT = "#10261f"
_GOLD = "#d9b36c"
_FG = "#f3efe5"
_MUTED = "#a8b7b0"
_ACCENT = "#50d2b5"
_LINE = "#f4a261"
_GRID = "#2f4e43"

_BTN_RED = "#b52121"
_BTN_BLACK = "#171717"
_BTN_GREEN = "#1f7a43"
_BTN_OUTSIDE = "#385f53"
_BTN_ACTIVE = "#5fcdb5"
_BTN_FG = "#ffffff"
_CHIP_FILL = "#f4cf3b"
_CHIP_EDGE = "#b99722"

_FONT_TITLE = ("Segoe UI Semibold", 14)
_FONT_LABEL = ("Segoe UI", 10)
_FONT_BTN = ("Segoe UI Semibold", 10)
_FONT_SMALL = ("Segoe UI", 9)
_FONT_MONO = ("Consolas", 9)


class RouletteApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Europaeisches Roulette")
        self.configure(bg=_BG)
        self.resizable(False, False)

        self.initial_balance: int = 100
        self.balance: int = self.initial_balance
        self.active_bets: list[dict] = []
        self.last_result: int | None = None
        self.current_mode = tk.StringVar(value="plein")
        self.stake_var = tk.StringVar(value="10")
        self.rounds_var = tk.StringVar(value="100")
        self.rotate_two_dozens_var = tk.BooleanVar(value=False)
        self.progression_var = tk.StringVar(value="normal")
        self.auto_play_active: bool = False

        self.round_index: int = 0
        self.balance_history: list[int] = [self.balance]
        self.round_history: list[dict] = []
        self.compare_balance_points: list[tuple[int, int]] = []
        self.show_compare_line: bool = False
        self._number_buttons: dict[int, tk.Button] = {}
        self._outside_buttons: dict[str, tk.Button] = {}
        self._chip_markers: list[tk.Canvas] = []

        self._build_info_bar()

        self._center_frame = tk.Frame(self, bg=_BG)
        self._center_frame.pack(fill="both")
        self._left_col = tk.Frame(self._center_frame, bg=_BG)
        self._left_col.pack(side="left", fill="both")
        self._right_col = tk.Frame(
            self._center_frame,
            bg=_CARD,
            highlightthickness=1,
            highlightbackground=_GOLD,
        )
        self._right_col.pack(side="left", fill="y", padx=(6, 10), pady=6)

        self._build_game_area()
        self._build_history_chart()
        self._build_round_history_panel()
        self._build_control_bar()
        self._build_progress_bar()
        self.update_ui()

    # ------------------------------------------------------------------
    # Layout-Aufbau
    # ------------------------------------------------------------------

    def _build_info_bar(self) -> None:
        bar = tk.Frame(self, bg=_CARD, highlightthickness=1, highlightbackground=_GOLD, pady=8)
        bar.pack(fill="x", padx=10, pady=(10, 6))

        self._lbl_balance = tk.Label(bar, text="", bg=_CARD, fg=_GOLD, font=_FONT_TITLE, width=21, anchor="w")
        self._lbl_balance.pack(side="left", padx=16)

        self._chk_rotate = tk.Checkbutton(
            bar,
            text="2 Dtz rotierend",
            variable=self.rotate_two_dozens_var,
            onvalue=True,
            offvalue=False,
            bg=_CARD,
            fg=_FG,
            selectcolor=_PANEL,
            activebackground=_CARD,
            activeforeground=_ACCENT,
            font=_FONT_SMALL,
            highlightthickness=0,
            bd=0,
            padx=6,
        )
        self._chk_rotate.pack(side="right", padx=(4, 12))

        tk.Label(bar, text="Progression:", bg=_CARD, fg=_MUTED, font=_FONT_SMALL).pack(side="right", padx=(12, 4))
        for label, value in [("Normal", "normal"), ("Marginale", "marginale"), ("Anti-Marginal", "anti_marginale")]:
            tk.Radiobutton(
                bar,
                text=label,
                variable=self.progression_var,
                value=value,
                bg=_CARD,
                fg=_FG,
                selectcolor=_PANEL,
                activebackground=_CARD,
                activeforeground=_ACCENT,
                font=_FONT_SMALL,
                highlightthickness=0,
                bd=0,
                padx=4,
            ).pack(side="right")

        self._lbl_result = tk.Label(bar, text="Letzter Wurf: -", bg=_CARD, fg=_FG, font=_FONT_LABEL, width=27, anchor="w")
        self._lbl_result.pack(side="right", padx=16)

    def _build_game_area(self) -> None:
        area = tk.Frame(self._left_col, bg=_CARD, highlightthickness=1, highlightbackground=_GOLD)
        area.pack(padx=10, pady=6)

        self._build_mode_selector(area)

        board = tk.Frame(area, bg=_PANEL, padx=10, pady=10)
        board.pack(fill="x", padx=8, pady=(0, 8))

        left_bets = tk.Frame(board, bg=_PANEL_ALT, padx=8, pady=8, highlightthickness=1, highlightbackground=_GRID)
        left_bets.pack(side="left", fill="y", padx=(0, 10))
        self._build_left_outside_bets(left_bets)

        table = tk.Frame(board, bg=_PANEL, padx=2, pady=2)
        table.pack(side="left")
        self._build_number_grid(table)

    def _build_mode_selector(self, parent: tk.Frame) -> None:
        frame = tk.Frame(parent, bg=_CARD, pady=8)
        frame.pack(fill="x", padx=12)

        tk.Label(frame, text="Innen-Einsatzmodus", bg=_CARD, fg=_MUTED, font=_FONT_LABEL).pack(side="left", padx=(0, 10))
        modes = [
            ("Plein", "plein"),
            ("Cheval", "cheval"),
            ("Transversale", "transversale"),
            ("Carre", "carre"),
            ("Sixain", "sixain"),
        ]
        for label, value in modes:
            tk.Radiobutton(
                frame,
                text=label,
                variable=self.current_mode,
                value=value,
                bg=_CARD,
                fg=_FG,
                selectcolor=_PANEL,
                activebackground=_CARD,
                activeforeground=_ACCENT,
                font=_FONT_SMALL,
                highlightthickness=0,
                bd=0,
            ).pack(side="left", padx=5)

    def _build_left_outside_bets(self, parent: tk.Frame) -> None:
        tk.Label(parent, text="Dutzend", bg=_PANEL_ALT, fg=_GOLD, font=_FONT_BTN).pack(anchor="w", pady=(0, 4))
        for label, bet_type in [("1. Dtz", "douzaine_1"), ("2. Dtz", "douzaine_2"), ("3. Dtz", "douzaine_3")]:
            self._outside_btn(parent, label, bet_type, width=11).pack(fill="x", pady=2)

        tk.Frame(parent, bg=_GRID, height=1).pack(fill="x", pady=8)

        tk.Label(parent, text="Einfache Chancen", bg=_PANEL_ALT, fg=_GOLD, font=_FONT_BTN).pack(anchor="w", pady=(0, 4))
        simple_bets = [
            ("ROT", "rouge", _BTN_RED),
            ("SCHWARZ", "noir", _BTN_BLACK),
            ("GERADE", "pair", _BTN_OUTSIDE),
            ("UNGERADE", "impair", _BTN_OUTSIDE),
            ("1-18", "manque", _BTN_OUTSIDE),
            ("19-36", "passe", _BTN_OUTSIDE),
        ]
        for label, bet_type, color in simple_bets:
            self._outside_btn(parent, label, bet_type, bg=color, width=11).pack(fill="x", pady=2)

    def _build_number_grid(self, parent: tk.Frame) -> None:
        grid = tk.Frame(parent, bg=_PANEL)
        grid.pack()

        btn0 = tk.Button(
            grid,
            text="0",
            width=18,
            font=_FONT_BTN,
            bg=_BTN_GREEN,
            fg=_BTN_FG,
            activebackground=_BTN_ACTIVE,
            relief="flat",
            bd=0,
            pady=8,
            command=lambda: self.on_number_click(0),
        )
        btn0.grid(row=0, column=0, columnspan=3, padx=2, pady=(2, 4), sticky="ew")
        self._number_buttons[0] = btn0

        for n in range(1, 37):
            row = ((n - 1) // 3) + 1
            col = (n - 1) % 3
            color = _BTN_RED if n in gl.RED else _BTN_BLACK
            btn = tk.Button(
                grid,
                text=str(n),
                width=6,
                font=_FONT_BTN,
                bg=color,
                fg=_BTN_FG,
                activebackground=_BTN_ACTIVE,
                relief="flat",
                bd=0,
                pady=4,
                command=lambda num=n: self.on_number_click(num),
            )
            btn.grid(row=row, column=col, padx=2, pady=2)
            self._number_buttons[n] = btn

        col_map = [("1. Kol", "colonne_1"), ("2. Kol", "colonne_2"), ("3. Kol", "colonne_3")]
        for idx, (label, bet_type) in enumerate(col_map):
            self._outside_btn(grid, label, bet_type, bg=_BTN_OUTSIDE, width=6).grid(
                row=13,
                column=idx,
                padx=2,
                pady=(6, 2),
                sticky="ew",
            )

    def _outside_btn(
        self,
        parent: tk.Widget,
        label: str,
        bet_type: str,
        bg: str = _BTN_OUTSIDE,
        width: int = 7,
    ) -> tk.Button:
        btn = tk.Button(
            parent,
            text=label,
            font=_FONT_BTN,
            width=width,
            bg=bg,
            fg=_BTN_FG,
            activebackground=_BTN_ACTIVE,
            activeforeground=_BTN_FG,
            relief="flat",
            bd=0,
            pady=6,
            command=lambda bt=bet_type: self.on_outside_click(bt),
        )
        self._outside_buttons[bet_type] = btn
        return btn

    def _build_history_chart(self) -> None:
        card = tk.Frame(self._left_col, bg=_CARD, highlightthickness=1, highlightbackground=_GOLD)
        card.pack(fill="x", padx=10, pady=(0, 6))

        tk.Label(
            card,
            text="Guthabenverlauf",
            bg=_CARD,
            fg=_GOLD,
            font=_FONT_BTN,
            anchor="w",
            padx=12,
            pady=6,
        ).pack(fill="x")

        self._chart_canvas = tk.Canvas(
            card,
            width=760,
            height=220,
            bg=_PANEL,
            bd=0,
            highlightthickness=0,
        )
        self._chart_canvas.pack(padx=10, pady=(0, 10))

    def _build_round_history_panel(self) -> None:
        parent = self._right_col

        tk.Label(
            parent,
            text="Spielverlauf",
            bg=_CARD,
            fg=_GOLD,
            font=_FONT_BTN,
            anchor="w",
            padx=10,
            pady=6,
        ).pack(fill="x")

        tk.Frame(parent, bg=_GRID, height=1).pack(fill="x")

        self._lbl_win_rate = tk.Label(
            parent,
            text="Gewinnquote: -",
            bg=_CARD,
            fg=_MUTED,
            font=_FONT_SMALL,
            anchor="w",
            padx=10,
            pady=4,
        )
        self._lbl_win_rate.pack(fill="x")

        tk.Frame(parent, bg=_GRID, height=1).pack(fill="x")

        tk.Label(
            parent,
            text=" Rd.  Zahl       Netto    Saldo",
            bg=_PANEL,
            fg=_MUTED,
            font=_FONT_MONO,
            anchor="w",
            padx=4,
            pady=2,
        ).pack(fill="x")

        list_frame = tk.Frame(parent, bg=_PANEL)
        list_frame.pack(fill="both", expand=True, padx=0, pady=0)

        scrollbar = tk.Scrollbar(list_frame, orient="vertical", bg=_PANEL, troughcolor=_PANEL_ALT)
        scrollbar.pack(side="right", fill="y")

        self._history_listbox = tk.Listbox(
            list_frame,
            yscrollcommand=scrollbar.set,
            bg=_PANEL,
            fg=_FG,
            font=_FONT_MONO,
            selectbackground=_PANEL_ALT,
            selectforeground=_FG,
            activestyle="none",
            relief="flat",
            bd=0,
            highlightthickness=0,
            width=32,
        )
        self._history_listbox.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=self._history_listbox.yview)

    def _build_control_bar(self) -> None:
        bar = tk.Frame(self, bg=_CARD, pady=8, highlightthickness=1, highlightbackground=_GOLD)
        bar.pack(fill="x", padx=10, pady=(0, 4))

        tk.Label(bar, text="Einsatz (EUR):", bg=_CARD, fg=_FG, font=_FONT_LABEL).pack(side="left", padx=(12, 4))
        tk.Entry(
            bar,
            textvariable=self.stake_var,
            width=6,
            font=_FONT_LABEL,
            bg=_PANEL,
            fg=_FG,
            insertbackground=_FG,
            relief="flat",
        ).pack(side="left", padx=(0, 10))

        tk.Label(bar, text="Runden:", bg=_CARD, fg=_FG, font=_FONT_LABEL).pack(side="left", padx=(0, 4))
        tk.Entry(
            bar,
            textvariable=self.rounds_var,
            width=6,
            font=_FONT_LABEL,
            bg=_PANEL,
            fg=_FG,
            insertbackground=_FG,
            relief="flat",
        ).pack(side="left", padx=(0, 12))

        self._btn_spin = tk.Button(
            bar,
            text="DREHEN",
            font=_FONT_BTN,
            bg=_ACCENT,
            fg="#09372f",
            activebackground="#6de2c7",
            relief="flat",
            bd=0,
            padx=12,
            pady=6,
            command=self.on_spin,
        )
        self._btn_spin.pack(side="left", padx=4)

        self._btn_reset = tk.Button(
            bar,
            text="RESET",
            font=_FONT_BTN,
            bg="#7a3d3d",
            fg=_BTN_FG,
            activebackground="#9f4f4f",
            relief="flat",
            bd=0,
            padx=12,
            pady=6,
            command=self.on_reset,
        )
        self._btn_reset.pack(side="left", padx=4)

        self._btn_auto = tk.Button(
            bar,
            text="AUTO-PLAY",
            font=_FONT_BTN,
            bg=_BTN_GREEN,
            fg=_BTN_FG,
            activebackground="#2b8c4f",
            relief="flat",
            bd=0,
            padx=12,
            pady=6,
            command=self.on_auto_play,
        )
        self._btn_auto.pack(side="left", padx=4)

        self._lbl_bets = tk.Label(
            bar,
            text="",
            bg=_CARD,
            fg=_MUTED,
            font=_FONT_SMALL,
            wraplength=360,
            justify="left",
        )
        self._lbl_bets.pack(side="left", padx=16)

    def _build_progress_bar(self) -> None:
        bar = tk.Frame(self, bg=_CARD, pady=4, highlightthickness=1, highlightbackground=_GOLD)
        bar.pack(fill="x", padx=10, pady=(0, 10))
        self._lbl_progress = tk.Label(bar, text="", bg=_CARD, fg=_ACCENT, font=_FONT_LABEL)
        self._lbl_progress.pack(side="left", padx=16)

    # ------------------------------------------------------------------
    # Event-Handler
    # ------------------------------------------------------------------

    def on_number_click(self, n: int) -> None:
        if self.auto_play_active:
            return
        amount = self._parse_stake()
        if amount is None:
            return
        mode = self.current_mode.get()
        try:
            bet_type, numbers = gl.resolve_inside_bet(mode, n)
        except ValueError as exc:
            self.show_error(str(exc))
            return
        self._place_bet(bet_type, numbers, amount)

    def on_outside_click(self, bet_type: str) -> None:
        if self.auto_play_active:
            return
        amount = self._parse_stake()
        if amount is None:
            return
        numbers = list(gl.OUTSIDE_BETS[bet_type])
        self._place_bet(bet_type, numbers, amount)

    def on_spin(self) -> None:
        if self.auto_play_active:
            return
        if not self.active_bets:
            self.show_error("Bitte zuerst Einsaetze setzen.")
            return

        result = gl.spin()
        self.last_result = result
        total_stake = sum(b["amount"] for b in self.active_bets)
        winnings = gl.calculate_winnings(result, self.active_bets)
        net = winnings - total_stake
        self.balance += winnings
        self.active_bets = []
        self._record_round(result, net)
        self.update_ui()

        result_text = gl.number_label(result)
        if winnings > 0:
            msg = f"Ergebnis: {result_text}\nGewinn: +{winnings} EUR"
        else:
            msg = f"Ergebnis: {result_text}\nKein Gewinn."
        messagebox.showinfo("Wurfergebnis", msg, parent=self)

    def on_reset(self) -> None:
        if self.auto_play_active:
            return
        self.balance = self.initial_balance
        self.active_bets = []
        self.last_result = None
        self.current_mode.set("plein")
        self.stake_var.set("10")
        self.rounds_var.set("100")
        self.round_index = 0
        self.balance_history = [self.balance]
        self.round_history = []
        self.compare_balance_points = []
        self.show_compare_line = False
        self._lbl_progress.config(text="")
        self.update_ui()

    # ------------------------------------------------------------------
    # Hilfsmethoden
    # ------------------------------------------------------------------

    def _record_round(self, number: int, net: int) -> None:
        self.round_index += 1
        self.balance_history.append(self.balance)
        self.round_history.append({
            "round": self.round_index,
            "number": number,
            "net": net,
            "balance": self.balance,
        })

    def _extract_two_douzaine_setup(self, bets: list[dict]) -> tuple[tuple[int, int], tuple[int, int]] | None:
        if len(bets) != 2:
            return None
        if any(b["type"] not in gl.DOUZINE_BET_TYPES for b in bets):
            return None

        indexed = sorted(
            ((gl.douzaine_index_from_bet_type(b["type"]), int(b["amount"])) for b in bets),
            key=lambda item: item[0],
        )
        pair = tuple(idx for idx, _ in indexed)
        if len(set(pair)) != 2:
            return None
        slot_amounts = tuple(amount for _, amount in indexed)
        return pair, slot_amounts

    def _build_douzaine_pair_bets(self, pair: tuple[int, int], slot_amounts: tuple[int, int]) -> list[dict]:
        pair_sorted = tuple(sorted(pair))
        return [
            gl.create_bet(
                gl.douzaine_bet_type(pair_sorted[0]),
                list(gl.OUTSIDE_BETS[gl.douzaine_bet_type(pair_sorted[0])]),
                slot_amounts[0],
            ),
            gl.create_bet(
                gl.douzaine_bet_type(pair_sorted[1]),
                list(gl.OUTSIDE_BETS[gl.douzaine_bet_type(pair_sorted[1])]),
                slot_amounts[1],
            ),
        ]

    def _parse_stake(self) -> int | None:
        try:
            amount = int(self.stake_var.get())
            if amount <= 0:
                raise ValueError
        except ValueError:
            self.show_error("Einsatz muss eine positive ganze Zahl sein.")
            return None

        if amount > self.balance:
            self.show_error(f"Nicht genug Guthaben. Verfuegbar: {self.balance} EUR")
            return None
        return amount

    def _place_bet(self, bet_type: str, numbers: list[int], amount: int) -> None:
        numbers_set = set(numbers)
        for existing in self.active_bets:
            if set(existing["numbers"]) == numbers_set and existing["type"] == bet_type:
                existing["amount"] += amount
                self.balance -= amount
                self.update_ui()
                return

        self.balance -= amount
        self.active_bets.append(gl.create_bet(bet_type, numbers, amount))
        self.update_ui()

    def update_ui(self) -> None:
        self._lbl_balance.config(text=f"Guthaben: {self.balance} EUR")
        if self.last_result is not None:
            self._lbl_result.config(text=f"Letzter Wurf: {gl.number_label(self.last_result)}")
        else:
            self._lbl_result.config(text="Letzter Wurf: -")
        self._lbl_bets.config(text=self._bets_summary())
        self._refresh_bet_chips()
        self._draw_balance_chart()
        self._refresh_round_history()

    def _refresh_round_history(self) -> None:
        total = len(self.round_history)
        if total == 0:
            self._lbl_win_rate.config(text="Gewinnquote: -")
        else:
            won = sum(1 for r in self.round_history if r["net"] > 0)
            pct = won / total * 100
            self._lbl_win_rate.config(
                text=f"Gewinnquote: {pct:.1f}%  |  Gewonnen: {won} / {total}"
            )

        lb = self._history_listbox
        lb.delete(0, tk.END)
        for entry in self.round_history:
            n = entry["number"]
            if n == 0:
                sym = "●"
                color_char = " "
            elif n in gl.RED:
                sym = "■"
                color_char = "R"
            else:
                sym = "■"
                color_char = "S"
            net = entry["net"]
            net_str = f"+{net}" if net >= 0 else str(net)
            line = (
                f" {entry['round']:>3}.  "
                f"{n:>2}{sym}{color_char}  "
                f"{net_str:>7} EUR  "
                f"{entry['balance']:>5} EUR"
            )
            lb.insert(tk.END, line)
            if net > 0:
                lb.itemconfigure(tk.END, fg=_ACCENT)
            elif net < 0:
                lb.itemconfigure(tk.END, fg="#e06060")
            else:
                lb.itemconfigure(tk.END, fg=_MUTED)
        lb.yview_moveto(1.0)

    def _refresh_bet_chips(self) -> None:
        for marker in self._chip_markers:
            marker.destroy()
        self._chip_markers = []
        self.update_idletasks()

        inside_types = {"plein", "cheval", "transversale", "carre", "sixain"}
        marked_numbers: set[int] = set()
        marked_outside: set[str] = set()

        for bet in self.active_bets:
            bet_type = bet["type"]
            if bet_type in inside_types:
                marked_numbers.update(bet["numbers"])
            else:
                marked_outside.add(bet_type)

        for number in marked_numbers:
            btn = self._number_buttons.get(number)
            if btn is not None:
                self._create_chip_marker(btn)

        for bet_type in marked_outside:
            btn = self._outside_buttons.get(bet_type)
            if btn is not None:
                self._create_chip_marker(btn)


    def _create_chip_marker(self, target_btn: tk.Button) -> None:
        parent = target_btn.master
        btn_w = target_btn.winfo_width()
        btn_h = target_btn.winfo_height()
        chip_size = max(10, min(18, int(min(btn_w, btn_h) * 0.42)))
        chip_x = target_btn.winfo_x() + int(btn_w * 0.80)
        chip_y = target_btn.winfo_y() + int(btn_h * 0.24)

        marker = tk.Canvas(
            parent,
            width=chip_size,
            height=chip_size,
            bg=target_btn.cget("bg"),
            bd=0,
            highlightthickness=0,
        )
        marker.create_oval(
            1,
            1,
            chip_size - 1,
            chip_size - 1,
            fill=_CHIP_FILL,
            outline=_CHIP_EDGE,
            width=1,
        )
        marker.place(x=chip_x, y=chip_y, anchor="center")
        # Chip-Entfernung per Klick ermöglichen
        marker.bind("<Button-1>", lambda event, btn=target_btn: self.on_chip_click(btn))
        self._chip_markers.append(marker)

    def on_chip_click(self, btn: tk.Button) -> None:
        """Entfernt den zugehörigen Einsatz, wenn auf einen Chip geklickt wird."""
        # Prüfen, ob Button eine Zahl (Innenfeld) oder ein Außentyp ist
        number = None
        bet_type = None
        # Innenfeld: Zahl
        for n, b in self._number_buttons.items():
            if b == btn:
                number = n
                break
        # Außentyp
        if number is None:
            for t, b in self._outside_buttons.items():
                if b == btn:
                    bet_type = t
                    break

        # Einsatz entfernen
        removed = False
        if number is not None:
            # Finde alle Bets, die diese Zahl enthalten (und Innenfeld sind)
            inside_types = {"plein", "cheval", "transversale", "carre", "sixain"}
            for bet in list(self.active_bets):
                if bet["type"] in inside_types and number in bet["numbers"]:
                    self.balance += bet["amount"]
                    self.active_bets.remove(bet)
                    removed = True
                    break
        elif bet_type is not None:
            for bet in list(self.active_bets):
                if bet["type"] == bet_type:
                    self.balance += bet["amount"]
                    self.active_bets.remove(bet)
                    removed = True
                    break
        if removed:
            self.update_ui()
        else:
            self.show_error("Zu diesem Chip wurde kein Einsatz gefunden.")

    def _bets_summary(self) -> str:
        if not self.active_bets:
            return "Keine aktiven Einsätze"
        parts = []
        for bet in self.active_bets:
            label = gl.BET_LABELS.get(bet["type"], bet["type"])
            if bet["type"] == "plein":
                label = f"Nr. {bet['numbers'][0]}"
            elif bet["type"] in ("cheval", "transversale", "carre", "sixain"):
                label = f"{label} {bet['numbers']}"
            parts.append(f"{label}: {bet['amount']} EUR")
        return "Einsätze: " + ", ".join(parts)

    def _draw_balance_chart(self) -> None:
        c = self._chart_canvas
        c.delete("all")

        width = int(c.cget("width"))
        height = int(c.cget("height"))

        left = 52
        right = width - 16
        top = 16
        bottom = height - 34

        c.create_rectangle(left, top, right, bottom, outline=_GRID, width=1)

        if not self.balance_history:
            return

        compare_values = [v for _, v in self.compare_balance_points] if self.show_compare_line else []
        min_y = min(min(self.balance_history), self.initial_balance, *(compare_values or [self.initial_balance]))
        max_y = max(max(self.balance_history), self.initial_balance, *(compare_values or [self.initial_balance]))
        if min_y == max_y:
            min_y -= 10
            max_y += 10
        padding = max(5, int((max_y - min_y) * 0.15))
        min_y -= padding
        max_y += padding

        y_steps = 4
        for i in range(y_steps + 1):
            y = top + (bottom - top) * i / y_steps
            value = max_y - (max_y - min_y) * i / y_steps
            c.create_line(left, y, right, y, fill=_GRID)
            c.create_text(left - 8, y, text=str(int(round(value))), fill=_MUTED, font=_FONT_SMALL, anchor="e")

        compare_round_max = max((round_no for round_no, _ in self.compare_balance_points), default=0)
        x_max = max(self.round_index, compare_round_max, 1)
        x_ticks = min(6, x_max)
        for i in range(x_ticks + 1):
            frac = i / max(1, x_ticks)
            x = left + (right - left) * frac
            round_value = int(round(x_max * frac))
            c.create_line(x, bottom, x, bottom + 4, fill=_MUTED)
            c.create_text(x, bottom + 16, text=str(round_value), fill=_MUTED, font=_FONT_SMALL)

        def map_x(round_no: int) -> float:
            return left + (right - left) * (round_no / max(1, x_max))

        def map_y(balance_value: int) -> float:
            return bottom - (bottom - top) * ((balance_value - min_y) / (max_y - min_y))

        baseline_y = map_y(self.initial_balance)
        c.create_line(left, baseline_y, right, baseline_y, fill=_GOLD, width=3)
        c.create_text(
            right - 6,
            baseline_y - 8,
            text=f"Start: {self.initial_balance} EUR",
            fill=_GOLD,
            font=_FONT_SMALL,
            anchor="e",
        )

        points: list[float] = []
        for idx, balance_value in enumerate(self.balance_history):
            points.extend([map_x(idx), map_y(balance_value)])

        if len(points) >= 4:
            c.create_line(*points, fill=_LINE, width=2, smooth=True)

        if self.show_compare_line and len(self.compare_balance_points) >= 2:
            compare_points: list[float] = []
            for round_no, compare_balance in self.compare_balance_points:
                compare_points.extend([map_x(round_no), map_y(compare_balance)])
            if len(compare_points) >= 4:
                c.create_line(*compare_points, fill=_MUTED, width=1, smooth=True, dash=(4, 2))
                c.create_text(
                    right - 6,
                    top + 10,
                    text="Vergleich: unveraendert",
                    fill=_MUTED,
                    font=_FONT_SMALL,
                    anchor="ne",
                )

        for i in range(0, len(points), 2):
            c.create_oval(points[i] - 2, points[i + 1] - 2, points[i] + 2, points[i + 1] + 2, fill=_ACCENT, outline="")

        last_x, last_y = points[-2], points[-1]
        c.create_text(last_x + 6, last_y - 8, text=f"{self.balance} EUR", fill=_FG, font=_FONT_SMALL, anchor="w")

        c.create_text((left + right) / 2, height - 8, text="Runden", fill=_FG, font=_FONT_LABEL)
        c.create_text(16, (top + bottom) / 2, text="Guthaben", fill=_FG, font=_FONT_LABEL, angle=90)

    def on_auto_play(self) -> None:
        if self.auto_play_active:
            return
        if not self.active_bets:
            self.show_error("Bitte zuerst Einsaetze setzen.")
            return

        # Im Normalfall keine Vergleichslinie vorbereiten.
        self.compare_balance_points = []
        self.show_compare_line = False

        self.auto_play_active = True
        self._lbl_progress.config(text="Auto-Play aktiv...")
        self.update_ui()
        self.after(100, self._auto_play_step)

    def _auto_play_step(self) -> None:
        if not self.auto_play_active:
            return
        if not self.active_bets:
            self.show_error("Bitte zuerst Einsaetze setzen.")
            return

        total_rounds = self._parse_rounds()
        if total_rounds is None:
            return

        template_bets: list[dict] = [dict(b) for b in self.active_bets]
        base_min_bet = sum(b["amount"] for b in template_bets)
        start_balance = self.balance + base_min_bet

        progression: str = self.progression_var.get()
        current_multiplier: int = 1

        rotating_setup = self._extract_two_douzaine_setup(template_bets)
        rotating_active = bool(self.rotate_two_dozens_var.get() and rotating_setup is not None)

        current_pair: tuple[int, int] | None = None
        static_pair: tuple[int, int] | None = None
        slot_amounts: tuple[int, int] | None = None
        compare_balance = self.balance

        if rotating_active and rotating_setup is not None:
            self.show_compare_line = True
            current_pair, slot_amounts = rotating_setup
            static_pair = current_pair
            self.compare_balance_points = [(self.round_index, compare_balance)]
        elif progression != "normal":
            self.show_compare_line = True
            self.compare_balance_points = [(self.round_index, compare_balance)]
        else:
            self.compare_balance_points = []
            self.show_compare_line = False

        self.auto_play_active = True
        self._disable_controls()
        if progression != "normal":
            prog_label = "Marginale" if progression == "marginale" else "Anti-Marginal"
            self._lbl_progress.config(text=f"Auto-Play startet - {total_rounds} Runden ({prog_label}) ...")
        elif rotating_active:
            self._lbl_progress.config(text=f"Auto-Play startet - {total_rounds} Runden (rotierend) ...")
        else:
            self._lbl_progress.config(text=f"Auto-Play startet - {total_rounds} Runden ...")

        def _play_round(runde: int) -> None:
            nonlocal current_pair, compare_balance, current_multiplier
            used_multiplier = current_multiplier
            current_stake = base_min_bet * used_multiplier

            if runde > 1:
                if self.balance < current_stake:
                    _finish(runde - 1, ruined=True)
                    return
                self.balance -= current_stake

                if rotating_active:
                    if compare_balance > 0:
                        if compare_balance < current_stake:
                            compare_balance = 0
                        else:
                            compare_balance -= current_stake
                elif progression != "normal":
                    if compare_balance > 0:
                        compare_balance = max(0, compare_balance - base_min_bet)

            if progression != "normal":
                self.active_bets = [
                    {**b, "amount": b["amount"] * used_multiplier} for b in template_bets
                ]
            else:
                self.active_bets = [dict(b) for b in template_bets]

            result = gl.spin()
            self.last_result = result

            if rotating_active and current_pair is not None and static_pair is not None and slot_amounts is not None:
                round_bets = self._build_douzaine_pair_bets(current_pair, slot_amounts)
                static_bets = self._build_douzaine_pair_bets(static_pair, slot_amounts)
                if used_multiplier != 1:
                    round_bets = [{**b, "amount": b["amount"] * used_multiplier} for b in round_bets]
                    static_bets = [{**b, "amount": b["amount"] * used_multiplier} for b in static_bets]
                winnings = gl.calculate_winnings(result, round_bets)
                if compare_balance > 0:
                    compare_balance += gl.calculate_winnings(result, static_bets)
                winning_dozen = gl.result_dozen_index(result)
                if winning_dozen is not None and winning_dozen in current_pair:
                    current_pair = gl.rotate_two_dozen_pair(winning_dozen)
            else:
                winnings = gl.calculate_winnings(result, self.active_bets)
                if progression != "normal" and compare_balance > 0:
                    compare_balance += gl.calculate_winnings(result, template_bets)

            self.balance += winnings
            round_net = winnings - current_stake

            # Multiplikator nach Progression anpassen
            if progression == "marginale":
                current_multiplier = 1 if round_net > 0 else current_multiplier * 2
            elif progression == "anti_marginale":
                current_multiplier = current_multiplier * 2 if round_net > 0 else 1

            # Chip-Overlays immer am Template-Einsatz (Basis) darstellen
            self.active_bets = [dict(b) for b in template_bets]
            self._record_round(result, round_net)

            if rotating_active or progression != "normal":
                self.compare_balance_points.append((self.round_index, compare_balance))

            delta = self.balance - start_balance
            sign = "+" if delta >= 0 else ""
            if progression != "normal":
                prog_label = "Marginale" if progression == "marginale" else "Anti-Marginal"
                mult_text = f" | {prog_label}: x{used_multiplier}"
            else:
                mult_text = ""
            self._lbl_progress.config(
                text=(
                    f"Runde {runde}/{total_rounds} | "
                    f"Saldo: {self.balance} EUR | "
                    f"Gesamt: {sign}{delta} EUR"
                    f"{mult_text}"
                )
            )
            self.update_ui()

            if runde < total_rounds:
                self.after(100, lambda: _play_round(runde + 1))
            else:
                self.after(100, lambda: _finish(runde, ruined=False))

        def _finish(done_rounds: int, *, ruined: bool) -> None:
            self.auto_play_active = False
            self._enable_controls()
            # Einsaetze fuer sichtbare Chip-Overlays nach Auto-Play beibehalten.
            self.active_bets = [dict(b) for b in template_bets]
            self.update_ui()
            final_delta = self.balance - start_balance
            sign = "+" if final_delta >= 0 else ""
            lines = [
                f"Gespielte Runden:  {done_rounds} von {total_rounds}",
                f"Startguthaben:     {start_balance} EUR",
                f"Endguthaben:       {self.balance} EUR",
                f"Gesamtergebnis:    {sign}{final_delta} EUR",
            ]
            if rotating_active:
                compare_delta = compare_balance - start_balance
                compare_sign = "+" if compare_delta >= 0 else ""
                lines.append(f"Vergleich statisch: {compare_balance} EUR ({compare_sign}{compare_delta} EUR)")
            if ruined:
                lines.append("\nGuthaben reichte nicht fuer weitere Runden.")
            messagebox.showinfo("Auto-Play Zusammenfassung", "\n".join(lines), parent=self)

        _play_round(1)

    def _parse_rounds(self) -> int | None:
        try:
            rounds = int(self.rounds_var.get())
            if rounds <= 0:
                raise ValueError
        except ValueError:
            self.show_error("Runden muss eine positive ganze Zahl sein.")
            return None

        if rounds > 10_000:
            self.show_error("Maximale Rundenzahl: 10.000")
            return None
        return rounds

    def _disable_controls(self) -> None:
        for btn in (self._btn_spin, self._btn_reset, self._btn_auto):
            btn.config(state="disabled")
        self._chk_rotate.config(state="disabled")

    def _enable_controls(self) -> None:
        for btn in (self._btn_spin, self._btn_reset, self._btn_auto):
            btn.config(state="normal")
        self._chk_rotate.config(state="normal")

    def show_error(self, msg: str) -> None:
        messagebox.showerror("Fehler", msg, parent=self)
