# Implementierungsplan: Europäisches Roulette in Python

## Projektparameter (bestätigt)

| Parameter | Entscheidung |
|---|---|
| Startguthaben | 100 € |
| Animationen | Schlichte Anzeige, keine Kugelanimation |
| Null-Regel | Bei 0 verlieren alle Einsätze (kein La Partage) |
| Tischlimit | Keines |
| Inside-Bet-Auswahl | Modus-Selector |

---

## Technologie-Entscheidung

**Tkinter** — kommt mit Python, kein separates Install, ausreichend für diese Anforderungen.

---

## Architektur (3 Module)

```
roulette/
├── main.py           # Einstiegspunkt
├── game_logic.py     # Roulette-Regeln, Auszahlungen, Zufallsgenerator
└── ui.py             # Tkinter-Interface
```

---

## Komponenten im Detail

### 1. `game_logic.py`

**Europäisches Roulette — Zahlen & Felder:**
- Zahlen 0–36 (37 Felder, kein 00)
- Jede Zahl hat feste Eigenschaften: Farbe (Rot/Schwarz/Grün), gerade/ungerade, Dutzend, Kolonne

**Alle Einsatztypen mit Quoten:**

| Kategorie | Einsatz | Auszahlung |
|---|---|---|
| Inside | Plein (1 Zahl) | 35:1 |
| Inside | Cheval (2 Zahlen) | 17:1 |
| Inside | Transversale pleine (3 Zahlen) | 11:1 |
| Inside | Carré (4 Zahlen) | 8:1 |
| Inside | Transversale simple (6 Zahlen) | 5:1 |
| Outside | Colonne (12 Zahlen) | 2:1 |
| Outside | Douzaine (12 Zahlen) | 2:1 |
| Outside | Rouge/Noir | 1:1 |
| Outside | Pair/Impair | 1:1 |
| Outside | Manque/Passe (1–18 / 19–36) | 1:1 |

**Sonderfall 0:** Alle Outside-Bets und Inside-Bets verlieren bei 0, außer ein direkter Plein auf 0.

---

### 2. Zufallszahlengenerator

```python
import secrets
# secrets.randbelow(37) — kryptografisch sicher, CSPRNG
```

**Warum `secrets` statt `random`?**
- `random` (Mersenne Twister) ist deterministisch und vorhersagbar, wenn der Seed bekannt ist
- `secrets` nutzt das OS-CSPRNG (`/dev/urandom` auf Linux, `BCryptGenRandom` auf Windows)
- Für eine Simulation ausreichend fair und nicht manipulierbar

---

### 3. `ui.py` — Interface-Struktur

```
┌─────────────────────────────────────────────────────┐
│  GUTHABEN: 100 €          LETZTER WURF: 17 (Rot)   │
├─────────────────────────────────────────────────────┤
│                                                     │
│  MODUS: [Plein][Cheval][Transv.][Carré][6er][→]    │
│                                                     │
│   [  0  ]                                           │
│   [ 1 ][ 2 ][ 3 ]  ← Zahlenfeld (klickbar)         │
│   [ 4 ][ 5 ][ 6 ]                                  │
│   ...                                               │
│   [34][35][36]                                      │
│                                                     │
│   [1.Dtz][2.Dtz][3.Dtz]  [1.Kol][2.Kol][3.Kol]   │
│   [ROT][SCHWARZ][GERADE][UNGERADE][1-18][19-36]    │
│                                                     │
├─────────────────────────────────────────────────────┤
│  Einsatz pro Feld: [____€]   [DREHEN]  [RESET]     │
│                                                     │
│  Aktive Einsätze:  Nr. 7 → 50€, Rot → 100€, ...   │
└─────────────────────────────────────────────────────┘
```

---

## Spielablauf-Logik

```
Klick auf Feld
    → Einsatz aus Eingabe lesen
    → Prüfen: Guthaben ≥ Einsatz?
    → Einsatz vom Guthaben abziehen
    → Feld zur aktiven Einsatzliste hinzufügen

[DREHEN]
    → Zufallszahl 0–36 ziehen (secrets.randbelow)
    → Für jeden aktiven Einsatz prüfen: Treffer?
    → Gewinn berechnen: Einsatz × Quote + Einsatz zurück
    → Guthaben aktualisieren
    → Ergebnis anzeigen
    → Einsatzliste leeren
```

---

## Modus-Selector — Funktionsweise

Der aktive Modus bestimmt, wie ein Klick auf das Zahlenfeld interpretiert wird:

| Modus | Klick auf | Ergebnis |
|---|---|---|
| Plein | eine Zahl | Einsatz auf genau diese Zahl |
| Cheval | eine Zahl | Einsatz auf diese + nächste Zahl (horizontal oder vertikal, je nach Position) |
| Transversale pleine | eine Zahl | Einsatz auf die 3er-Reihe dieser Zahl |
| Carré | eine Zahl | Einsatz auf den 4er-Block (Zahl + rechts + unten + rechts-unten) |
| Transversale simple | eine Zahl | Einsatz auf zwei benachbarte 3er-Reihen (6 Zahlen) |

Bei ungültigen Kombinationen (z.B. Carré an Tischrand) → Fehlermeldung, kein Einsatz.

---

## Datenmodell: Aktive Einsätze

```python
# Liste von Dicts
active_bets = [
    {"type": "plein",    "numbers": [17],              "amount": 10},
    {"type": "rouge",    "numbers": [1,3,5,...],        "amount": 20},
    {"type": "cheval",   "numbers": [14, 17],           "amount": 5},
    {"type": "douzaine", "numbers": [13,...,24],        "amount": 15},
]
```

Mehrfache Einsätze auf dasselbe Feld werden **addiert** (Casino-Standard).

---

## Gewinnberechnung

```python
def calculate_winnings(result: int, bets: list) -> int:
    total = 0
    for bet in bets:
        if result in bet["numbers"]:
            total += bet["amount"] * (quote + 1)  # Einsatz zurück + Gewinn
    return total
```

Guthaben-Update: `guthaben = guthaben + total_winnings`
(Einsätze wurden bereits beim Setzen abgezogen.)

---

## Fallstricke

**1. Cheval & Carré — Positionsvalidierung**
Nicht jede Zahl erlaubt jeden Modus. Beispiel: Zahl 3 hat keinen rechten Nachbarn → kein Cheval nach rechts möglich. Muss pro Klick geprüft werden.

**2. Mehrfache Einsätze auf dasselbe Feld**
Zweiter Klick auf "Rot" → Einsatz wird addiert, nicht ersetzt.

**3. Guthaben-Unterschreitung**
Summe aller aktiven Einsätze darf Guthaben nicht überschreiten. Prüfung bei jedem Klick, nicht erst beim Drehen. Minimum: 0 €.

**4. Gewinnberechnung: Einsatz zurück**
`Rückzahlung = Einsatz + (Einsatz × Quote)` — der Einsatz wurde bereits abgezogen, muss bei Gewinn explizit zurückgegeben werden.

**5. Null-Sonderfall**
- Farbe: Grün
- Kein gerade/ungerade, kein Dutzend, keine Kolonne, keine Manque/Passe
- Alle Outside-Bets verlieren
- Nur ein Plein direkt auf 0 gewinnt (35:1)

**6. Tkinter: Kein `time.sleep()`**
Für spätere Erweiterungen (z.B. kurze Verzögerung beim Drehen): `after()` statt `sleep()` verwenden, damit die UI nicht einfriert.

**7. Eingabevalidierung**
Einsatzbetrag muss eine positive ganze Zahl sein. Leere Eingabe oder Text → Fehlermeldung statt Absturz.

---

## Reihenfolge der Implementierung

1. `game_logic.py` — Zahlentabelle, Einsatztypen, Gewinnberechnung, RNG
2. Unit-Tests der Logik (manuell, kein Framework nötig)
3. `ui.py` — Zahlenfeld, Outside-Bets, Modus-Selector
4. Verbindung UI ↔ Logik
5. Guthaben-Anzeige & Einsatzliste
6. `main.py` — Einstiegspunkt
