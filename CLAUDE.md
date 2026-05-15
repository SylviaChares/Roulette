# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Projekt-Überblick

Europäisches Roulette in Python — zwei parallele Stränge:

1. **Risikoanalyse** (`risiko/`): mathematische Analyse von Wettestrategien per Markov-DP und Monte-Carlo-Simulation
2. **Spielsimulation** (`roulette/`, geplant): interaktives Tkinter-GUI nach Architektur in `roulette_plan.md`

## Umgebung

```powershell
# Virtuelle Umgebung aktivieren (Windows PowerShell)
.venv\Scripts\Activate.ps1

# Pakete installieren (eigenes Hilfsskript)
python install_packages.py <pfad_zur_packages.txt>

# Einzelne Analyseskripte ausführen
python risiko/roulette_markov_v01.py
python risiko/roulette_monte_carlo_v01.py
python risiko/vier_modelle_einfach.py
```

## Architektur der Risikoanalyse (`risiko/`)

Alle Skripte analysieren dieselbe Kernfrage: Wie hoch ist P(Ruin) / P(Profit) nach N Runden, ausgehend von 100 € Startkapital?

**Strategien (in allen Analysemodulen gleich benannt):**
- `"simple_chance"` — 10 € auf einfache Chance (Rot/Schwarz), 18/37 Gewinnchance
- `"two_dozens"` — je 10 € auf zwei Dutzende, 24/37 Gewinnchance
- `"combo_even_two_d"` — 10 € Rot + 10 € D1 + 10 € D2, Gesamteinsatz 30 €, 4 mögliche Nettoergebnisse

**Ansätze (drei Methoden, kreuzvalidiert):**
- `vier_modelle_einfach.py` — exakte Binomial-Berechnung + Normalapproximation + Markov-DP + Monte-Carlo für einfache Chance
- `roulette_markov_v01.py` / `v02.py` / `v03.py` — Markov-DP für alle drei Strategien, mit Übergangsmatrix oder DP-Array
- `roulette_monte_carlo_v01.py` — Monte-Carlo-Simulation für alle drei Strategien

**Wichtige Konventionen im Code:**
- Bankroll wird intern in diskreten Einheiten (`unit`, typisch 10 €) gespeichert
- Absorbierende Zustände: Ruin (0 €), Gewinnkappung (`budget * cap_factor`), zu wenig Geld für Einsatz
- `combo_outcome_distribution()` ist in mehreren Modulen dupliziert — gibt `{netto_euro: p}` zurück
- `max_state_value = budget * cap_factor` (Standard: 200 € bei 100 € Start)

**Rückgabeformat aller Analysefunktionen:**
```python
{
    "prob_ruin": float,    # P(Endkapital == 0)
    "prob_profit": float,  # P(Endkapital > budget)
    "prob_mid": float,     # P(0 < Endkapital <= budget)
    "exp_ruin_round": float | None,
}
```

## Geplante Spielsimulation (noch nicht implementiert)

Architektur laut `roulette_plan.md`:
```
roulette/
├── main.py        # Einstiegspunkt
├── game_logic.py  # Roulette-Regeln, Auszahlungen, RNG (secrets.randbelow)
└── ui.py          # Tkinter-Interface
```

Wichtige Designentscheidungen aus dem Plan:
- RNG: `secrets.randbelow(37)` (kryptografisch sicher, kein `random`)
- Einsatz-Datenmodell: Liste von Dicts `{"type", "numbers", "amount"}`
- Mehrfache Einsätze auf dasselbe Feld werden addiert
- `tkinter.after()` statt `time.sleep()` für Verzögerungen
- Null-Regel: alle Einsätze verlieren bei 0 (kein La Partage)
