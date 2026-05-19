import secrets

# Rote Zahlen — identisch zur Risikoanalyse in risiko/
RED: frozenset[int] = frozenset({1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36})
BLACK: frozenset[int] = frozenset(set(range(1, 37)) - RED)

# Auszahlungsquoten (Netto, ohne Einsatz)
PAYOUTS: dict[str, int] = {
    "plein":        35,
    "cheval":       17,
    "transversale": 11,
    "carre":         8,
    "sixain":        5,
    "colonne":       2,
    "colonne_1":     2,
    "colonne_2":     2,
    "colonne_3":     2,
    "douzaine":      2,
    "douzaine_1":    2,
    "douzaine_2":    2,
    "douzaine_3":    2,
    "rouge":         1,
    "noir":          1,
    "pair":          1,
    "impair":        1,
    "manque":        1,
    "passe":         1,
}

# Außeneinsätze: Einsatztyp → Zahlenmenge
OUTSIDE_BETS: dict[str, frozenset[int]] = {
    "rouge":       RED,
    "noir":        BLACK,
    "pair":        frozenset(range(2, 37, 2)),
    "impair":      frozenset(range(1, 37, 2)),
    "manque":      frozenset(range(1, 19)),
    "passe":       frozenset(range(19, 37)),
    "douzaine_1":  frozenset(range(1, 13)),
    "douzaine_2":  frozenset(range(13, 25)),
    "douzaine_3":  frozenset(range(25, 37)),
    "colonne_1":   frozenset(range(1, 37, 3)),
    "colonne_2":   frozenset(range(2, 37, 3)),
    "colonne_3":   frozenset(range(3, 37, 3)),
}

DOUZINE_BET_TYPES: frozenset[str] = frozenset({"douzaine_1", "douzaine_2", "douzaine_3"})

# Etiketten für die Einsatzanzeige
BET_LABELS: dict[str, str] = {
    "rouge": "Rot", "noir": "Schwarz", "pair": "Gerade", "impair": "Ungerade",
    "manque": "1–18", "passe": "19–36",
    "douzaine_1": "1. Dtz", "douzaine_2": "2. Dtz", "douzaine_3": "3. Dtz",
    "colonne_1": "1. Kol", "colonne_2": "2. Kol", "colonne_3": "3. Kol",
    "plein": "Plein", "cheval": "Cheval", "transversale": "Transv.",
    "carre": "Carré", "sixain": "Sixain",
}

# Eigenschaften jeder Zahl 0–36
def _build_number_props() -> dict[int, dict]:
    props: dict[int, dict] = {}
    props[0] = {"color": "green", "even": None, "dozen": None, "column": None}
    for n in range(1, 37):
        props[n] = {
            "color":  "red" if n in RED else "black",
            "even":   n % 2 == 0,
            "dozen":  1 if n <= 12 else (2 if n <= 24 else 3),
            "column": (n % 3) or 3,
        }
    return props

NUMBER_PROPS: dict[int, dict] = _build_number_props()


# ---------------------------------------------------------------------------
# Modus-Hilfsfunktionen — geben Zahlenmengen für einen Klick zurück
# ---------------------------------------------------------------------------

def get_plein_numbers(n: int) -> list[int]:
    return [n]


def get_cheval_numbers(n: int) -> list[int]:
    """Bevorzugt rechten Nachbarn (n, n+1); fällt auf unteren Nachbarn zurück (n, n+3)."""
    if n == 0:
        raise ValueError("Cheval auf 0 nicht möglich — bitte Plein wählen.")
    col = NUMBER_PROPS[n]["column"]
    if col != 3:
        return [n, n + 1]
    if n <= 33:
        return [n, n + 3]
    raise ValueError(f"Cheval auf {n} nicht möglich: kein rechter oder unterer Nachbar.")


def get_transversale_numbers(n: int) -> list[int]:
    """3er-Reihe, die n enthält."""
    if n == 0:
        raise ValueError("Transversale auf 0 nicht möglich.")
    row_start = ((n - 1) // 3) * 3 + 1
    return [row_start, row_start + 1, row_start + 2]


def get_carre_numbers(n: int) -> list[int]:
    """4er-Block: n, n+1, n+3, n+4. Nur wenn n nicht rechter Rand und n≤33."""
    if n == 0:
        raise ValueError("Carré auf 0 nicht möglich.")
    col = NUMBER_PROPS[n]["column"]
    if col == 3:
        raise ValueError(f"Carré auf {n} nicht möglich: {n} ist am rechten Rand.")
    if n > 33:
        raise ValueError(f"Carré auf {n} nicht möglich: keine Reihe darunter.")
    return [n, n + 1, n + 3, n + 4]


def get_sixain_numbers(n: int) -> list[int]:
    """Zwei benachbarte 3er-Reihen (6 Zahlen), startend mit der Reihe von n."""
    if n == 0:
        raise ValueError("Sixain auf 0 nicht möglich.")
    row_start = ((n - 1) // 3) * 3 + 1
    if row_start + 5 > 36:
        raise ValueError(f"Sixain auf {n} nicht möglich: keine zweite Reihe darunter.")
    return list(range(row_start, row_start + 6))


# Dispatch-Tabelle für Innen-Modi
_MODE_FUNCS = {
    "plein":        get_plein_numbers,
    "cheval":       get_cheval_numbers,
    "transversale": get_transversale_numbers,
    "carre":        get_carre_numbers,
    "sixain":       get_sixain_numbers,
}


def resolve_inside_bet(mode: str, n: int) -> tuple[str, list[int]]:
    """Gibt (bet_type, numbers) für einen Innen-Klick zurück. Wirft ValueError bei ungültiger Position."""
    if mode not in _MODE_FUNCS:
        raise ValueError(f"Unbekannter Modus: {mode}")
    numbers = _MODE_FUNCS[mode](n)
    return mode, numbers


# ---------------------------------------------------------------------------
# Kernfunktionen
# ---------------------------------------------------------------------------

def spin() -> int:
    """Zieht kryptografisch sichere Zufallszahl 0–36."""
    return secrets.randbelow(37)


def create_bet(bet_type: str, numbers: list[int], amount: int) -> dict:
    return {"type": bet_type, "numbers": list(numbers), "amount": amount}


def douzaine_bet_type(dozen_index: int) -> str:
    if dozen_index not in (1, 2, 3):
        raise ValueError("dozen_index muss 1, 2 oder 3 sein.")
    return f"douzaine_{dozen_index}"


def douzaine_index_from_bet_type(bet_type: str) -> int:
    if bet_type not in DOUZINE_BET_TYPES:
        raise ValueError(f"Kein Dutzend-Einsatztyp: {bet_type}")
    return int(bet_type.rsplit("_", maxsplit=1)[1])


def result_dozen_index(result: int) -> int | None:
    if result == 0:
        return None
    return NUMBER_PROPS[result]["dozen"]


def rotate_two_dozen_pair(winning_dozen: int) -> tuple[int, int]:
    if winning_dozen not in (1, 2, 3):
        raise ValueError("winning_dozen muss 1, 2 oder 3 sein.")
    pair = tuple(sorted({1, 2, 3} - {winning_dozen}))
    return pair[0], pair[1]


def calculate_winnings(result: int, bets: list[dict]) -> int:
    """
    Gesamtrückzahlung für alle gewonnenen Einsätze.
    Formel: amount * (quote + 1) — Einsatz wurde bereits abgezogen.
    """
    total = 0
    for bet in bets:
        if result in bet["numbers"]:
            payout = PAYOUTS[bet["type"]]
            total += bet["amount"] * (payout + 1)
    return total


def number_label(n: int) -> str:
    """Kurzbezeichnung einer Zahl für die Ergebnisanzeige."""
    color = NUMBER_PROPS[n]["color"]
    farbe = {"red": "Rot", "black": "Schwarz", "green": "Grün"}[color]
    return f"{n} ({farbe})"


def simulate_baseline_winnings(balance: int, bets: list[dict]) -> int:
    """
    Simulates the winnings for baseline bets without any progression logic.
    This function calculates the net winnings based on the current balance and bets.

    Args:
        balance (int): The current balance.
        bets (list[dict]): The list of active bets.

    Returns:
        int: The net winnings for the baseline bets.
    """
    result = spin()
    return calculate_winnings(result, bets) - sum(bet["amount"] for bet in bets)
