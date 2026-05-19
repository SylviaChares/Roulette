"""
Voll realistische europäische Roulette-Simulation mit Integer-Budgets,
Median-Auswertung und CSV-Export.

Anwendung:
    python risiko/simulation_engine.py

Merkmale
- Reales europäisches Roulette mit Zahlen 0-36
- Zero wird als eigener Verlustfall behandelt
- Rot/Schwarz über echte Roulette-Zahlenmengen
- Dutzende: 1-12, 13-24, 25-36
- Kolonnen gemäß echtem Tableau
- Integer-Budgets und ganzzahlige Einsätze
- CSV-Export für Zusammenfassung und Einzelläufe
- Erweiterbares Strategie-Interface
"""
import csv
import logging
import random
import statistics
import math
import time
from pathlib import Path
from typing import Callable, List, Dict, Any

logger = logging.getLogger("roulette_simulation")
if not logger.handlers:
    ch = logging.StreamHandler()
    formatter = logging.Formatter('%(asctime)s [%(levelname)s] %(message)s')
    ch.setFormatter(formatter)
    logger.addHandler(ch)
logger.setLevel(logging.INFO)

RED_NUMBERS = {
    1, 3, 5, 7, 9, 12, 14, 16, 18,
    19, 21, 23, 25, 27, 30, 32, 34, 36,
}
BLACK_NUMBERS = {
    2, 4, 6, 8, 10, 11, 13, 15, 17,
    20, 22, 24, 26, 28, 29, 31, 33, 35,
}
DOZEN_1 = set(range(1, 13))
DOZEN_2 = set(range(13, 25))
DOZEN_3 = set(range(25, 37))
COLUMN_1 = {1, 4, 7, 10, 13, 16, 19, 22, 25, 28, 31, 34}
COLUMN_2 = {2, 5, 8, 11, 14, 17, 20, 23, 26, 29, 32, 35}
COLUMN_3 = {3, 6, 9, 12, 15, 18, 21, 24, 27, 30, 33, 36}
LOW_NUMBERS = set(range(1, 19))
HIGH_NUMBERS = set(range(19, 37))
EVEN_NUMBERS = {n for n in range(1, 37) if n % 2 == 0}
ODD_NUMBERS = {n for n in range(1, 37) if n % 2 == 1}


class Strategy:
    def __init__(self, name: str, min_budget: int, bet_func: Callable[[int, random.Random], int]):
        self.name = name
        self.min_budget = int(min_budget)
        self.bet_func = bet_func

    def can_play(self, bankroll: int) -> bool:
        return bankroll >= self.min_budget

    def play_round(self, bankroll: int, rng: random.Random) -> int:
        gain = self.bet_func(bankroll, rng)
        return int(gain)

    def reset(self) -> None:
        reset_func = getattr(self.bet_func, "reset", None)
        if callable(reset_func):
            reset_func()


def even_chance_bet(covered_numbers: set[int], stake: int = 1) -> Callable[[int, random.Random], int]:
    def _bet(bankroll: int, rng: random.Random) -> int:
        if bankroll < stake:
            return 0
        number = rng.randint(0, 36)
        win = number in covered_numbers
        return stake if win else -stake
    return _bet


def dozen_bet_factory(dozen_numbers: set[int], stake: int = 1) -> Callable[[int, random.Random], int]:
    def _bet(bankroll: int, rng: random.Random) -> int:
        if bankroll < stake:
            return 0
        number = rng.randint(0, 36)
        win = number in dozen_numbers
        return 2 * stake if win else -stake
    return _bet


def column_bet_factory(column_numbers: set[int], stake: int = 1) -> Callable[[int, random.Random], int]:
    def _bet(bankroll: int, rng: random.Random) -> int:
        if bankroll < stake:
            return 0
        number = rng.randint(0, 36)
        win = number in column_numbers
        return 2 * stake if win else -stake
    return _bet


def two_dozens_bet_factory(dozen_a: set[int], dozen_b: set[int], stake_per_dozen: int = 1) -> Callable[[int, random.Random], int]:
    covered_numbers = set(dozen_a) | set(dozen_b)
    total_stake = 2 * stake_per_dozen

    def _bet(bankroll: int, rng: random.Random) -> int:
        if bankroll < total_stake:
            return 0
        number = rng.randint(0, 36)
        win = number in covered_numbers
        return stake_per_dozen if win else -total_stake
    return _bet


def rotating_two_dozens_bet_factory(
    start_pair: tuple[int, int] = (1, 2),
    stake_per_dozen: int = 1,
) -> Callable[[int, random.Random], int]:
    if stake_per_dozen < 1:
        raise ValueError("stake_per_dozen muss >= 1 sein.")

    pair = tuple(int(v) for v in start_pair)
    if len(pair) != 2:
        raise ValueError("start_pair muss genau zwei Dutzend-Indizes enthalten.")

    start_pair_set = frozenset(pair)
    if len(start_pair_set) != 2 or not start_pair_set.issubset({1, 2, 3}):
        raise ValueError("start_pair muss aus zwei verschiedenen Werten aus {1, 2, 3} bestehen.")

    total_stake = 2 * stake_per_dozen
    current_pair = start_pair_set

    def _bet(bankroll: int, rng: random.Random) -> int:
        nonlocal current_pair
        if bankroll < total_stake:
            return 0

        number = rng.randint(0, 36)
        if number == 0:
            return -total_stake

        if number <= 12:
            winning_dozen = 1
        elif number <= 24:
            winning_dozen = 2
        else:
            winning_dozen = 3

        if winning_dozen in current_pair:
            current_pair = frozenset({1, 2, 3} - {winning_dozen})
            return stake_per_dozen

        return -total_stake

    def _reset() -> None:
        nonlocal current_pair
        current_pair = start_pair_set

    _bet.reset = _reset
    return _bet


def straight_up_bet_factory(target_number: int, stake: int = 1) -> Callable[[int, random.Random], int]:
    if not 0 <= target_number <= 36:
        raise ValueError("target_number muss zwischen 0 und 36 liegen.")

    def _bet(bankroll: int, rng: random.Random) -> int:
        if bankroll < stake:
            return 0
        number = rng.randint(0, 36)
        win = number == target_number
        return 35 * stake if win else -stake
    return _bet


def martingale_bet_factory(
    covered_numbers: set[int],
    base_stake: int = 1,
    payout_factor: int = 1,
    max_doublings: int | None = None,
) -> Callable[[int, random.Random], int]:
    """Marginale-Strategie: Einsatz verdoppeln nach Verlust, Reset nach Gewinn.

    payout_factor=1 fuer einfache Chancen (1:1), payout_factor=2 fuer Dutzende/Kolonnen (2:1).
    max_doublings begrenzt die maximale Einsatzverdopplung (None = unbegrenzt).
    """
    if base_stake < 1:
        raise ValueError("base_stake muss >= 1 sein.")
    if payout_factor < 1:
        raise ValueError("payout_factor muss >= 1 sein.")

    max_stake = base_stake * (2 ** max_doublings) if max_doublings is not None else None
    current_stake = base_stake

    def _bet(bankroll: int, rng: random.Random) -> int:
        nonlocal current_stake
        # All-in wenn Guthaben kleiner als aktueller Einsatz
        actual_stake = min(current_stake, bankroll)
        number = rng.randint(0, 36)
        if number in covered_numbers:
            current_stake = base_stake
            return payout_factor * actual_stake
        else:
            next_stake = current_stake * 2
            if max_stake is not None:
                next_stake = min(next_stake, max_stake)
            current_stake = next_stake
            return -actual_stake

    def _reset() -> None:
        nonlocal current_stake
        current_stake = base_stake

    _bet.reset = _reset
    return _bet


def anti_martingale_bet_factory(
    covered_numbers: set[int],
    base_stake: int = 1,
    payout_factor: int = 1,
    max_doublings: int | None = None,
) -> Callable[[int, random.Random], int]:
    """Anti-Marginal-Strategie: Einsatz verdoppeln nach Gewinn, Reset nach Verlust.

    payout_factor=1 fuer einfache Chancen (1:1), payout_factor=2 fuer Dutzende/Kolonnen (2:1).
    max_doublings begrenzt die maximale Einsatzverdopplung (None = unbegrenzt).
    """
    if base_stake < 1:
        raise ValueError("base_stake muss >= 1 sein.")
    if payout_factor < 1:
        raise ValueError("payout_factor muss >= 1 sein.")

    max_stake = base_stake * (2 ** max_doublings) if max_doublings is not None else None
    current_stake = base_stake

    def _bet(bankroll: int, rng: random.Random) -> int:
        nonlocal current_stake
        actual_stake = min(current_stake, bankroll)
        number = rng.randint(0, 36)
        if number in covered_numbers:
            next_stake = current_stake * 2
            if max_stake is not None:
                next_stake = min(next_stake, max_stake)
            current_stake = next_stake
            return payout_factor * actual_stake
        else:
            current_stake = base_stake
            return -actual_stake

    def _reset() -> None:
        nonlocal current_stake
        current_stake = base_stake

    _bet.reset = _reset
    return _bet


def export_results_to_csv(results: Dict[str, Any], output_dir: str = "output/roulette_csv_realistic") -> None:
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    summary_file = output_path / "simulation_summary.csv"
    overview_file = output_path / "strategy_overview.csv"
    runs_file = output_path / "simulation_runs.csv"

    with summary_file.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "strategy",
            "ruin_prob",
            "survival_prob",
            "expected_end_budget",
            "median_end_budget",
            "min_end_budget",
            "max_end_budget",
            "ruin_count",
            "survival_count",
            "ruin_round_mean",
            "ruin_round_median",
            "ruin_round_min",
            "ruin_round_max",
            "ruin_round_count",
            "simulations",
        ])
        for name, r in results.items():
            writer.writerow([
                name,
                r["ruin_prob"],
                r["survival_prob"],
                r["expected_end_budget"],
                r["median_end_budget"],
                r["min_end_budget"],
                r["max_end_budget"],
                r["ruin_count"],
                r["survival_count"],
                r["ruin_round_mean"],
                r["ruin_round_median"],
                r["ruin_round_min"],
                r["ruin_round_max"],
                r["ruin_round_count"],
                len(r["end_budgets"]),
            ])

    with overview_file.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "strategy",
            "expected_end_budget",
            "median_end_budget",
            "ruin_prob",
            "survival_prob",
            "ruin_round_mean",
            "ruin_round_median",
            "ruin_round_min",
            "ruin_round_max",
        ])
        for name, r in results.items():
            writer.writerow([
                name,
                r["expected_end_budget"],
                r["median_end_budget"],
                r["ruin_prob"],
                r["survival_prob"],
                r["ruin_round_mean"],
                r["ruin_round_median"],
                r["ruin_round_min"],
                r["ruin_round_max"],
            ])

    with runs_file.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "strategy",
            "simulation_index",
            "end_budget",
            "ruined",
            "ruin_round",
            "ruin_reason",
        ])
        for name, r in results.items():
            for idx, run in enumerate(r["run_records"], start=1):
                writer.writerow([
                    name,
                    idx,
                    run["end_budget"],
                    int(run["ruined"]),
                    run["ruin_round"],
                    run["ruin_reason"],
                ])

    logger.info("CSV-Ausgabe geschrieben nach: %s", output_path.resolve())
    logger.info("Summary-Datei: %s", summary_file.resolve())
    logger.info("Overview-Datei: %s", overview_file.resolve())
    logger.info("Runs-Datei: %s", runs_file.resolve())


def print_strategy_overview(results: Dict[str, Any]) -> None:
    header = (
        "Strategie".ljust(16)
        + "Erwartet".rjust(12)
        + "Median".rjust(10)
        + "Ruin P".rjust(10)
        + "Ueberleben P".rjust(13)
        + "Ruin-Runde Mean".rjust(17)
        + "Ruin-Runde Median".rjust(19)
    )
    print("\nGesamt-Uebersicht Strategien")
    print(header)
    print("-" * len(header))

    for name, r in results.items():
        ruin_round_mean = "-" if r["ruin_round_mean"] is None else f"{r['ruin_round_mean']}"
        ruin_round_median = "-" if r["ruin_round_median"] is None else f"{r['ruin_round_median']}"
        line = (
            name.ljust(16)
            + f"{r['expected_end_budget']:.2f}".rjust(12)
            + f"{r['median_end_budget']}".rjust(10)
            + f"{r['ruin_prob']:.3f}".rjust(10)
            + f"{r['survival_prob']:.3f}".rjust(13)
            + ruin_round_mean.rjust(17)
            + ruin_round_median.rjust(19)
        )
        print(line)


def run_performance_benchmark(
    strategies: List[Strategy],
    benchmark_cases: List[Dict[str, int]] | None = None,
    repeats: int = 3,
    seed: int = 42,
) -> List[Dict[str, Any]]:
    """
    Kleine, reproduzierbare Laufzeit-Benchmark fuer simulate_strategies.

    benchmark_cases erwartet pro Eintrag mindestens:
      - start_budget
      - max_rounds
      - n_simulations
    """
    if benchmark_cases is None:
        benchmark_cases = [
            {"start_budget": 100, "max_rounds": 200, "n_simulations": 2000},
            {"start_budget": 100, "max_rounds": 500, "n_simulations": 5000},
        ]

    if repeats < 1:
        raise ValueError("repeats muss >= 1 sein.")

    benchmark_results: List[Dict[str, Any]] = []

    for case in benchmark_cases:
        start_budget = int(case["start_budget"])
        max_rounds = int(case["max_rounds"])
        n_simulations = int(case["n_simulations"])

        durations = []
        for run_idx in range(repeats):
            started = time.perf_counter()
            simulate_strategies(
                strategies=strategies,
                start_budget=start_budget,
                max_rounds=max_rounds,
                n_simulations=n_simulations,
                seed=seed + run_idx,
                log_level=logging.ERROR,
                return_dataframe=False,
                hist_bins=20,
                export_csv=False,
                track_budget_history=False,
            )
            durations.append(time.perf_counter() - started)

        mean_seconds = sum(durations) / len(durations)
        min_seconds = min(durations)
        max_seconds = max(durations)

        # Theoretischer Workload fuer grobe Throughput-Schaetzung.
        nominal_round_ops = n_simulations * max_rounds * len(strategies)
        nominal_rounds_per_second = nominal_round_ops / mean_seconds if mean_seconds > 0 else None
        simulations_per_second = n_simulations / mean_seconds if mean_seconds > 0 else None

        benchmark_results.append(
            {
                "start_budget": start_budget,
                "max_rounds": max_rounds,
                "n_simulations": n_simulations,
                "repeats": repeats,
                "mean_seconds": mean_seconds,
                "min_seconds": min_seconds,
                "max_seconds": max_seconds,
                "simulations_per_second": simulations_per_second,
                "nominal_rounds_per_second": nominal_rounds_per_second,
            }
        )

    return benchmark_results


def print_benchmark_overview(benchmark_results: List[Dict[str, Any]]) -> None:
    print("\nPerformance-Benchmark")
    header = (
        "Start".rjust(7)
        + "Rounds".rjust(10)
        + "Sims".rjust(10)
        + "Mean(s)".rjust(12)
        + "Min(s)".rjust(10)
        + "Max(s)".rjust(10)
        + "Sims/s".rjust(12)
        + "NominalRounds/s".rjust(18)
    )
    print(header)
    print("-" * len(header))

    for row in benchmark_results:
        sims_per_sec = (
            "-"
            if row["simulations_per_second"] is None
            else f"{row['simulations_per_second']:.0f}"
        )
        nominal_rounds_per_sec = (
            "-"
            if row["nominal_rounds_per_second"] is None
            else f"{row['nominal_rounds_per_second']:.0f}"
        )
        line = (
            f"{row['start_budget']}".rjust(7)
            + f"{row['max_rounds']}".rjust(10)
            + f"{row['n_simulations']}".rjust(10)
            + f"{row['mean_seconds']:.3f}".rjust(12)
            + f"{row['min_seconds']:.3f}".rjust(10)
            + f"{row['max_seconds']:.3f}".rjust(10)
            + sims_per_sec.rjust(12)
            + nominal_rounds_per_sec.rjust(18)
        )
        print(line)


def simulate_strategies(
    strategies: List[Strategy],
    start_budget: int = 100,
    max_rounds: int = 1000,
    n_simulations: int = 10000,
    seed: int = 42,
    log_level: int = logging.INFO,
    return_dataframe: bool = False,
    hist_bins: int = 20,
    export_csv: bool = True,
    csv_output_dir: str = "output/roulette_csv_realistic",
    track_budget_history: bool = False,
) -> Dict[str, Any]:
    logger.setLevel(log_level)
    rng = random.Random(seed)
    use_numpy_hist = False
    np_module = None
    try:
        import numpy as np

        use_numpy_hist = True
        np_module = np
    except ImportError:
        pass

    use_pandas = False
    pd_module = None
    if return_dataframe:
        try:
            import pandas as pd

            use_pandas = True
            pd_module = pd
        except ImportError:
            pass

    strategy_names = [s.name for s in strategies]
    min_budgets = [s.min_budget for s in strategies]
    play_round_funcs = [s.play_round for s in strategies]
    n_strategies = len(strategies)
    debug_enabled = logger.isEnabledFor(logging.DEBUG)

    per_strategy = [
        {
            "end_budgets": [],
            "ruin_count": 0,
            "survival_count": 0,
            "ruin_rounds": [],
            "budget_history": [] if track_budget_history else None,
            "run_records": [],
        }
        for _ in range(n_strategies)
    ]

    for _ in range(n_simulations):
        for strategy in strategies:
            strategy.reset()

        budgets = [int(start_budget)] * n_strategies
        active = [True] * n_strategies
        ruined = [False] * n_strategies
        ruin_round = [None] * n_strategies
        ruin_reason = [None] * n_strategies

        history = None
        if track_budget_history:
            history = [[int(start_budget)] for _ in range(n_strategies)]

        for round_num in range(1, max_rounds + 1):
            for idx in range(n_strategies):
                if not active[idx]:
                    continue

                current_budget = budgets[idx]
                if current_budget < min_budgets[idx]:
                    active[idx] = False
                    ruined[idx] = True
                    ruin_round[idx] = round_num
                    ruin_reason[idx] = "insufficient_budget"
                    if debug_enabled:
                        logger.debug(
                            "[%s] Runde %d: Nicht genug Budget fuer Einsatz. Budget=%d",
                            strategy_names[idx],
                            round_num,
                            current_budget,
                        )
                    continue

                gain = play_round_funcs[idx](current_budget, rng)
                new_budget = current_budget + gain
                if new_budget < 0:
                    new_budget = 0
                budgets[idx] = new_budget

                if debug_enabled:
                    logger.debug(
                        "[%s] Runde %d: Einsatz=%+d, Neues Budget=%d",
                        strategy_names[idx],
                        round_num,
                        gain,
                        new_budget,
                    )

                if track_budget_history:
                    history[idx].append(new_budget)

                if new_budget == 0:
                    active[idx] = False
                    ruined[idx] = True
                    ruin_round[idx] = round_num
                    ruin_reason[idx] = "zero"
                    if debug_enabled:
                        logger.debug("[%s] Ruin in Runde %d", strategy_names[idx], round_num)

            if not any(active):
                if debug_enabled:
                    logger.debug("Alle Strategien ausgeschieden in Runde %d", round_num)
                break

        for idx in range(n_strategies):
            strategy_result = per_strategy[idx]
            end_budget = int(budgets[idx])
            strategy_result["end_budgets"].append(end_budget)

            if track_budget_history:
                strategy_result["budget_history"].append(history[idx])

            if ruined[idx]:
                strategy_result["ruin_count"] += 1
                strategy_result["ruin_rounds"].append(ruin_round[idx])
            else:
                strategy_result["survival_count"] += 1

            strategy_result["run_records"].append(
                {
                    "end_budget": end_budget,
                    "ruined": ruined[idx],
                    "ruin_round": ruin_round[idx],
                    "ruin_reason": ruin_reason[idx] or "none",
                }
            )

    results: Dict[str, Any] = {}
    for idx, strategy in enumerate(strategies):
        res = per_strategy[idx]
        end_budgets = res["end_budgets"]
        ruin_rounds = res["ruin_rounds"]

        res["ruin_prob"] = res["ruin_count"] / n_simulations
        res["survival_prob"] = res["survival_count"] / n_simulations
        res["expected_end_budget"] = sum(end_budgets) / n_simulations
        res["median_end_budget"] = statistics.median(end_budgets)

        res["min_end_budget"] = min(end_budgets)
        res["max_end_budget"] = max(end_budgets)

        if ruin_rounds:
            res["ruin_round_mean"] = math.floor(sum(ruin_rounds) / len(ruin_rounds))
            res["ruin_round_median"] = math.floor(statistics.median(ruin_rounds))
            res["ruin_round_min"] = min(ruin_rounds)
            res["ruin_round_max"] = max(ruin_rounds)
            res["ruin_round_count"] = len(ruin_rounds)
        else:
            res["ruin_round_mean"] = None
            res["ruin_round_median"] = None
            res["ruin_round_min"] = None
            res["ruin_round_max"] = None
            res["ruin_round_count"] = 0

        if use_numpy_hist:
            hist, bin_edges = np_module.histogram(end_budgets, bins=hist_bins)
            res["end_budget_hist"] = (hist.tolist(), bin_edges.tolist())
        else:
            res["end_budget_hist"] = None

        if return_dataframe:
            if use_pandas:
                res["end_budgets_df"] = pd_module.DataFrame({
                    "end_budget": end_budgets,
                    "ruined": [int(v["ruined"]) for v in res["run_records"]],
                    "ruin_round": [v["ruin_round"] for v in res["run_records"]],
                    "ruin_reason": [v["ruin_reason"] for v in res["run_records"]],
                })
            else:
                res["end_budgets_df"] = None

        results[strategy.name] = res

    if export_csv:
        export_results_to_csv(results, output_dir=csv_output_dir)

    return results


if __name__ == "__main__":
    strategies = [
        Strategy("rot", 1, even_chance_bet(RED_NUMBERS, stake=1)),
        Strategy("schwarz", 1, even_chance_bet(BLACK_NUMBERS, stake=1)),
        Strategy("gerade", 1, even_chance_bet(EVEN_NUMBERS, stake=1)),
        Strategy("ungerade", 1, even_chance_bet(ODD_NUMBERS, stake=1)),
        Strategy("manque", 1, even_chance_bet(LOW_NUMBERS, stake=1)),
        Strategy("passe", 1, even_chance_bet(HIGH_NUMBERS, stake=1)),
        Strategy("1_dutzend", 1, dozen_bet_factory(DOZEN_1, stake=1)),
        Strategy("2_dutzende_1_2", 2, two_dozens_bet_factory(DOZEN_1, DOZEN_2, stake_per_dozen=1)),
        Strategy("2_dutzende_rotierend_1_2", 2, rotating_two_dozens_bet_factory(start_pair=(1, 2), stake_per_dozen=1)),
        Strategy("kolonne_1", 1, column_bet_factory(COLUMN_1, stake=1)),
        Strategy("plein_17", 1, straight_up_bet_factory(17, stake=1)),
        Strategy("marginale_rot", 1, martingale_bet_factory(RED_NUMBERS, base_stake=1, payout_factor=1)),
        Strategy("anti_marginale_rot", 1, anti_martingale_bet_factory(RED_NUMBERS, base_stake=1, payout_factor=1)),
        Strategy("marginale_1_dutzend", 1, martingale_bet_factory(DOZEN_1, base_stake=1, payout_factor=2)),
        Strategy("anti_marginale_1_dutzend", 1, anti_martingale_bet_factory(DOZEN_1, base_stake=1, payout_factor=2)),
    ]

    res = simulate_strategies(
        strategies,
        start_budget=100,
        max_rounds=1000,
        n_simulations=1000,
        seed=42,
        log_level=logging.WARNING,
        return_dataframe=False,
        hist_bins=20,
        export_csv=True,
        csv_output_dir="output/roulette_csv_realistic",
        track_budget_history=False,
    )

    print_strategy_overview(res)

    print("\nRuin-Runden Kennzahlen pro Strategie")
    for name, r in res.items():
        print(f"Strategie: {name}")
        print(f"  Ruin-Wahrscheinlichkeit: {r['ruin_prob']:.3f}")
        print(f"  Ueberlebenswahrscheinlichkeit: {r['survival_prob']:.3f}")
        print(f"  Erwartetes Endbudget: {r['expected_end_budget']:.2f}")
        print(f"  Median Endbudget: {r['median_end_budget']}")
        print(
            f"  Ruin-Runde (Mean/Median/Min/Max): {r['ruin_round_mean']} / {r['ruin_round_median']} / {r['ruin_round_min']} / {r['ruin_round_max']}"
        )
        print()

    print("CSV-Dateien wurden erzeugt in: output/roulette_csv_realistic/")
    print("  - output/roulette_csv_realistic/simulation_summary.csv")
    print("  - output/roulette_csv_realistic/strategy_overview.csv")
    print("  - output/roulette_csv_realistic/simulation_runs.csv")

    run_benchmark = False
    if run_benchmark:
        benchmark_data = run_performance_benchmark(
            strategies=strategies,
            benchmark_cases=[
                {"start_budget": 100, "max_rounds": 300, "n_simulations": 3000},
                {"start_budget": 100, "max_rounds": 600, "n_simulations": 6000},
            ],
            repeats=3,
            seed=42,
        )
        print_benchmark_overview(benchmark_data)