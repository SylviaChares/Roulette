# Europäisches Roulette

Interaktives Roulette-Spiel mit Tkinter-GUI sowie mathematische Risikoanalyse per Markov-DP und Monte-Carlo-Simulation.

---

## Schnellstart

```powershell
# Virtuelle Umgebung aktivieren
.venv\Scripts\Activate.ps1

# Spiel starten
python roulette/main.py
```

---

## Spielanleitung

### Ziel

Starte mit **100 €** Guthaben. Setze auf Zahlen oder Felder, drehe das Rad und versuche, dein Kapital zu vermehren.

### Ablauf

1. **Einsatzbetrag** im Feld unten links eingeben (positive ganze Zahl)
2. **Modus wählen** (für Inneneinsätze, siehe unten)
3. **Auf ein Feld klicken** — der Einsatz wird sofort vom Guthaben abgezogen
4. Beliebig viele Einsätze kombinieren
5. **DREHEN** — das Ergebnis erscheint als Meldung
6. **RESET** — alle aktiven Einsätze werden zurückgebucht

---

### Einsatztypen & Auszahlungen

#### Inneneinsätze (Modus-Selector oben)

| Modus | Klick auf | Abgedeckte Zahlen | Quote |
|---|---|---|---|
| **Plein** | eine Zahl | genau diese Zahl | 35:1 |
| **Cheval** | eine Zahl | diese + rechter Nachbar (bzw. unterer, wenn am Rand) | 17:1 |
| **Transv.** | eine Zahl | 3er-Reihe dieser Zahl | 11:1 |
| **Carré** | eine Zahl | 4er-Block (diese + rechts + unten + diagonal) | 8:1 |
| **6er** | eine Zahl | zwei benachbarte 3er-Reihen | 5:1 |

> Ungültige Kombinationen (z.B. Carré am rechten Rand) werden mit einer Fehlermeldung abgewiesen.

#### Außeneinsätze (Buttons unter dem Zahlenfeld)

| Button | Abgedeckte Zahlen | Quote |
|---|---|---|
| 1. / 2. / 3. Dtz | 1–12 / 13–24 / 25–36 | 2:1 |
| 1. / 2. / 3. Kol | Kolonne 1 / 2 / 3 | 2:1 |
| ROT / SCHWARZ | 18 rote / 18 schwarze Zahlen | 1:1 |
| GERADE / UNGERADE | 2–36 / 1–35 | 1:1 |
| 1–18 / 19–36 | Manque / Passe | 1:1 |

#### Sonderregel Null (0)

Bei **0** verlieren alle Außeneinsätze. Nur ein direkter **Plein auf 0** gewinnt (35:1). Kein La Partage.

---

### Gewinnberechnung

Einsätze werden beim Setzen sofort abgezogen. Bei einem Treffer erhältst du zurück:

```
Rückzahlung = Einsatz × (Quote + 1)
```

Beispiel: 10 € Plein auf Nr. 17, Treffer → 10 × 36 = **360 €**

---

## Risikoanalyse (`risiko/`)

Die Skripte in `risiko/` analysieren drei Wettstrategien mathematisch:

| Strategie | Beschreibung | Gesamteinsatz/Runde |
|---|---|---|
| `simple_chance` | 10 € auf einfache Chance (z.B. Rot) | 10 € |
| `two_dozens` | je 10 € auf zwei Dutzende | 20 € |
| `combo_even_two_d` | 10 € Rot + 10 € D1 + 10 € D2 | 30 € |

### Skripte ausführen

```powershell
# Markov-DP (exakte Wahrscheinlichkeiten)
python risiko/roulette_markov_v01.py

# Monte-Carlo-Simulation (100.000 Pfade)
python risiko/roulette_monte_carlo_v01.py

# Vier Methoden im Vergleich (Binomial, Normalapprox., Markov, MC)
python risiko/vier_modelle_einfach.py
```

Jedes Skript gibt `prob_ruin`, `prob_profit` und `prob_mid` aus — jeweils für 100 € Startkapital und 30 Runden.

---

## Projektstruktur

```
Roulette/
├── roulette/
│   ├── game_logic.py   # Regeln, Auszahlungen, RNG (secrets)
│   ├── ui.py           # Tkinter-Interface
│   └── main.py         # Einstiegspunkt
├── risiko/
│   ├── roulette_markov_v01–v03.py
│   ├── roulette_monte_carlo_v01.py
│   └── vier_modelle_einfach.py
└── roulette_plan.md    # Ursprünglicher Implementierungsplan
```
