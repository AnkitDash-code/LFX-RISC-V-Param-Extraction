"""
Main entry point – benchmark all GroqCloud and OpenRouter models against
RISC-V specification parameter extraction test snippets.

Usage:
    python main.py                    # run all models
    python main.py --provider groq    # only Groq models
    python main.py --provider openrouter  # only OpenRouter models
    python main.py --model llama-3.3-70b-versatile  # single model by ID
    python main.py --list             # list all configured models
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import yaml

from config import (
    GROQ_API_KEY,
    OPENROUTER_API_KEY,
    GROQ_MODELS,
    OPENROUTER_MODELS,
    ALL_MODELS,
    ModelConfig,
)
from prompt import TEST_SNIPPETS
from runner import run_model


# ---------------------------------------------------------------------------
# Pretty-printing helpers
# ---------------------------------------------------------------------------

SEPARATOR = "=" * 78
THIN_SEP = "-" * 78


def print_header():
    print()
    print(SEPARATOR)
    print("  RISC-V Architectural Parameter Extraction – Model Benchmark")
    print(SEPARATOR)
    print(f"  Date      : {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}")
    print(f"  Snippets  : {len(TEST_SNIPPETS)}")
    print(f"  Models    : {len(ALL_MODELS)} configured")
    print(SEPARATOR)
    print()


def print_model_start(idx: int, total: int, model: ModelConfig):
    print(f"[{idx}/{total}] {model.display_name}")
    print(f"        provider={model.provider}  id={model.model_id}  cat={model.category}")
    if model.notes:
        print(f"        note: {model.notes}")


def print_snippet_result(sr: dict):
    status = "OK" if not sr.get("error") else "ERR"
    yaml_ok = "Y" if sr["yaml_valid"] else "N"
    print(
        f"    {sr['snippet_id']:<22s}  "
        f"P={sr['precision']:.2f}  R={sr['recall']:.2f}  F1={sr['f1']:.2f}  "
        f"YAML={yaml_ok}  {sr['latency_seconds']:.1f}s  [{status}]"
    )
    if sr.get("error"):
        print(f"      ERROR: {sr['error'][:120]}")
    if sr["false_positives"]:
        print(f"      FP: {sr['false_positives']}")
    if sr["false_negatives"]:
        print(f"      FN: {sr['false_negatives']}")


def print_model_aggregate(agg: dict):
    print(THIN_SEP)
    print(
        f"    AGGREGATE →  "
        f"P={agg['avg_precision']:.3f}  R={agg['avg_recall']:.3f}  "
        f"F1={agg['avg_f1']:.3f}  "
        f"YAML_valid={agg['yaml_valid_rate']:.0%}  "
        f"errors={agg['error_count']}  "
        f"latency={agg['total_latency_seconds']:.1f}s  "
        f"tokens_in={agg['total_input_tokens']}  tokens_out={agg['total_output_tokens']}"
    )
    print()


def print_leaderboard(results: list[dict]):
    print()
    print(SEPARATOR)
    print("  LEADERBOARD (sorted by avg F1)")
    print(SEPARATOR)
    ranked = sorted(results, key=lambda r: r["aggregate"]["avg_f1"], reverse=True)
    print(
        f"  {'#':<4s} {'Model':<45s} {'Prov':<12s} "
        f"{'P':>5s} {'R':>5s} {'F1':>5s} {'YAML':>5s} {'Err':>4s} {'Lat':>7s}"
    )
    print(f"  {'-'*4} {'-'*45} {'-'*12} {'-'*5} {'-'*5} {'-'*5} {'-'*5} {'-'*4} {'-'*7}")
    for i, r in enumerate(ranked, 1):
        a = r["aggregate"]
        print(
            f"  {i:<4d} {r['display_name']:<45s} {r['provider']:<12s} "
            f"{a['avg_precision']:5.3f} {a['avg_recall']:5.3f} {a['avg_f1']:5.3f} "
            f"{a['yaml_valid_rate']:5.0%} {a['error_count']:4d} "
            f"{a['total_latency_seconds']:6.1f}s"
        )
    print()


# ---------------------------------------------------------------------------
# Save results
# ---------------------------------------------------------------------------

def save_results(results: list[dict], output_dir: Path):
    output_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Full JSON report
    json_path = output_dir / f"benchmark_{ts}.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"  Full report  : {json_path}")

    # Leaderboard YAML
    leaderboard = []
    for r in sorted(results, key=lambda x: x["aggregate"]["avg_f1"], reverse=True):
        leaderboard.append({
            "model_id": r["model_id"],
            "display_name": r["display_name"],
            "provider": r["provider"],
            "category": r["category"],
            **r["aggregate"],
        })
    yaml_path = output_dir / f"leaderboard_{ts}.yaml"
    with open(yaml_path, "w", encoding="utf-8") as f:
        yaml.dump(leaderboard, f, default_flow_style=False, sort_keys=False)
    print(f"  Leaderboard  : {yaml_path}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def list_models():
    """Print all configured models and exit."""
    print("\nConfigured models:\n")
    fmt = "  {:<55s} {:<12s} {:<12s}"
    print(fmt.format("MODEL ID", "PROVIDER", "CATEGORY"))
    print(fmt.format("-" * 55, "-" * 12, "-" * 12))
    for m in ALL_MODELS:
        print(fmt.format(m.model_id, m.provider, m.category))
    print(f"\nTotal: {len(ALL_MODELS)} models\n")


def main():
    parser = argparse.ArgumentParser(
        description="Benchmark LLMs on RISC-V parameter extraction."
    )
    parser.add_argument(
        "--provider",
        choices=["groq", "openrouter", "all"],
        default="all",
        help="Which provider(s) to test (default: all)",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help="Test a single model by its model_id substring",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List configured models and exit",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=0.3,
        help="Sampling temperature (default: 0.3)",
    )
    parser.add_argument(
        "--max-tokens",
        type=int,
        default=4096,
        help="Max completion tokens (default: 4096)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=120.0,
        help="Request timeout in seconds (default: 120)",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=3.0,
        help="Seconds between requests to same model (default: 3)",
    )
    parser.add_argument(
        "--delay-models",
        type=float,
        default=5.0,
        help="Seconds between different models (default: 5)",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=None,
        help="Directory for result files (default: ./results)",
    )
    args = parser.parse_args()

    if args.list:
        list_models()
        return

    # Select models
    if args.model:
        models = [m for m in ALL_MODELS if args.model in m.model_id]
        if not models:
            print(f"No model found matching '{args.model}'")
            print("Use --list to see available models.")
            sys.exit(1)
    elif args.provider == "groq":
        models = GROQ_MODELS
    elif args.provider == "openrouter":
        models = OPENROUTER_MODELS
    else:
        models = ALL_MODELS

    # Validate API keys
    groq_needed = any(m.provider == "groq" for m in models)
    or_needed = any(m.provider == "openrouter" for m in models)

    if groq_needed and not GROQ_API_KEY:
        print("ERROR: GROQ_API_KEY not set. Copy .env.example to .env and fill in your key.")
        sys.exit(1)
    if or_needed and not OPENROUTER_API_KEY:
        print("ERROR: OPENROUTER_API_KEY not set. Copy .env.example to .env and fill in your key.")
        sys.exit(1)

    print_header()
    print(f"  Testing {len(models)} model(s)...\n")

    results = []
    for i, model in enumerate(models, 1):
        print_model_start(i, len(models), model)
        result = run_model(
            model,
            snippets=TEST_SNIPPETS,
            temperature=args.temperature,
            max_tokens=args.max_tokens,
            timeout=args.timeout,
            delay_between=args.delay,
        )
        for sr in result["snippets"]:
            print_snippet_result(sr)
        print_model_aggregate(result["aggregate"])
        results.append(result)

        if i < len(models):
            print(f"  (waiting {args.delay_models}s before next model...)\n")
            time.sleep(args.delay_models)

    # Leaderboard
    print_leaderboard(results)

    # Save results
    output_dir = Path(args.output_dir) if args.output_dir else Path(__file__).parent / "results"
    save_results(results, output_dir)

    print("\nDone.\n")


if __name__ == "__main__":
    main()
