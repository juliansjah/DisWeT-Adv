"""
DisWeT Command Line Interface.

Provides orchestration only (I/O, argument parsing, logging).
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import pandas as pd

from diswet.core import DisWeTConfig, DisWeTEngine
from diswet.io import write_result_to_json

# ============================ LOGGING ============================


def setup_logger(verbose: bool) -> logging.Logger:
    logger = logging.getLogger("diswet")
    logger.setLevel(logging.DEBUG if verbose else logging.INFO)

    handler = logging.StreamHandler()
    formatter = logging.Formatter("[%(asctime)s] %(levelname)s - %(message)s")
    handler.setFormatter(formatter)

    if not logger.handlers:
        logger.addHandler(handler)

    return logger


# ============================ CLI ============================


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="diswet")

    subparsers = parser.add_subparsers(dest="command", required=True)

    run = subparsers.add_parser("run", help="Run DisWeT pipeline")

    run.add_argument(
        "--weather",
        required=True,
        type=Path,
        help="Hourly weather CSV (Datetime index, column: T2M)",
    )

    run.add_argument(
        "--energy",
        required=True,
        type=Path,
        help="Monthly energy CSV (Datetime index, column: kWh)",
    )

    run.add_argument(
        "--out",
        required=True,
        type=Path,
        help="Output JSON file",
    )

    run.add_argument(
        "--intervention-date",
        required=True,
        type=str,
        help="Intervention date (YYYY-MM-DD)",
    )

    run.add_argument(
        "--mc-iter",
        type=int,
        default=1000,
        help="Monte Carlo iterations",
    )

    run.add_argument(
        "--verbose",
        action="store_true",
        help="Verbose logging",
    )

    return parser.parse_args()


# ============================ LOADERS ============================


def load_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    df = pd.read_csv(path, index_col=0, parse_dates=True)

    if df.empty:
        raise ValueError(f"CSV is empty: {path}")

    return df


# ============================ COMMANDS ============================


def run_command(args: argparse.Namespace) -> None:
    logger = setup_logger(args.verbose)

    logger.info("Loading input data")

    weather = load_csv(args.weather)
    energy = load_csv(args.energy)

    config = DisWeTConfig(
        intervention_date=pd.Timestamp(args.intervention_date),
        results_dir=args.out.parent,
        monte_carlo_iter=args.mc_iter,
    )

    engine = DisWeTEngine(config, logger)

    logger.info("Running DisWeT engine")
    result = engine.run(weather, energy)

    logger.info("Writing output JSON")
    write_result_to_json(
        result,
        args.out,
        overwrite=True,
    )

    logger.info(f"Done. Result written to {args.out}")


# ============================ ENTRYPOINT ============================


def main() -> None:
    args = parse_args()

    if args.command == "run":
        run_command(args)
    else:
        raise RuntimeError(f"Unknown command: {args.command}")


if __name__ == "__main__":
    main()
