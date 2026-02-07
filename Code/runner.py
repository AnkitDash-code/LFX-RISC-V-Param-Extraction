"""
Model testing / benchmarking runner.

Runs each model against every test snippet, scores the output, and collects
results into a structured report.
"""

from __future__ import annotations

import re
import time
import yaml
from dataclasses import dataclass, field

from config import ModelConfig
from api_client import chat_completion
from prompt import SYSTEM_PROMPT, TEST_SNIPPETS, build_user_prompt


# ---------------------------------------------------------------------------
# Scoring helpers
# ---------------------------------------------------------------------------

def _extract_yaml_block(text: str) -> str:
    """Pull the first YAML block out of a response (fenced or raw)."""
    # Try fenced ```yaml ... ```
    m = re.search(r"```ya?ml\s*\n(.*?)```", text, re.DOTALL)
    if m:
        return m.group(1).strip()
    # Try fenced ``` ... ```
    m = re.search(r"```\s*\n(.*?)```", text, re.DOTALL)
    if m:
        return m.group(1).strip()
    # Fallback: treat entire response as YAML
    return text.strip()


def _parse_parameter_names(text: str) -> list[str]:
    """Parse YAML response and return list of extracted parameter names."""
    yaml_text = _extract_yaml_block(text)
    try:
        data = yaml.safe_load(yaml_text)
    except yaml.YAMLError:
        return []

    if data is None:
        return []

    params = []
    if isinstance(data, dict):
        params_list = data.get("parameters", [])
    elif isinstance(data, list):
        params_list = data
    else:
        return []

    if not isinstance(params_list, list):
        return []

    for p in params_list:
        if isinstance(p, dict) and "name" in p:
            params_list_name = p["name"].strip().upper()
            params.append(params_list_name)
    return params


def score_response(response_text: str, expected: list[str]) -> dict:
    """
    Score a model response against expected parameter names.

    Returns dict with precision, recall, f1, true_positives, false_positives,
    false_negatives, and yaml_valid flag.
    """
    extracted = _parse_parameter_names(response_text)
    expected_set = {n.upper() for n in expected}
    extracted_set = set(extracted)

    tp = expected_set & extracted_set
    fp = extracted_set - expected_set
    fn = expected_set - extracted_set

    precision = len(tp) / len(extracted_set) if extracted_set else (1.0 if not expected_set else 0.0)
    recall = len(tp) / len(expected_set) if expected_set else (1.0 if not extracted_set else 0.0)
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0

    # Check if YAML was parseable
    yaml_text = _extract_yaml_block(response_text)
    yaml_valid = False
    try:
        yaml.safe_load(yaml_text)
        yaml_valid = True
    except yaml.YAMLError:
        pass

    return {
        "extracted_params": sorted(extracted),
        "expected_params": sorted(expected),
        "true_positives": sorted(tp),
        "false_positives": sorted(fp),
        "false_negatives": sorted(fn),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "yaml_valid": yaml_valid,
    }


# ---------------------------------------------------------------------------
# Run a single model against all snippets
# ---------------------------------------------------------------------------

def run_model(
    model: ModelConfig,
    snippets: list[dict] | None = None,
    temperature: float = 0.3,
    max_tokens: int = 4096,
    timeout: float = 120.0,
    delay_between: float = 2.0,
) -> dict:
    """
    Test a single model on all snippets and return a full result dict.
    """
    if snippets is None:
        snippets = TEST_SNIPPETS

    model_result = {
        "model_id": model.model_id,
        "display_name": model.display_name,
        "provider": model.provider,
        "category": model.category,
        "notes": model.notes,
        "snippets": [],
        "aggregate": {},
    }

    total_precision = 0.0
    total_recall = 0.0
    total_f1 = 0.0
    total_latency = 0.0
    total_input_tokens = 0
    total_output_tokens = 0
    yaml_valid_count = 0
    error_count = 0
    n = len(snippets)

    for i, snippet in enumerate(snippets):
        user_prompt = build_user_prompt(snippet)
        api_result = chat_completion(
            model=model,
            system_prompt=SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
        )

        if api_result["error"]:
            scores = {
                "extracted_params": [],
                "expected_params": sorted(snippet["expected_params"]),
                "true_positives": [],
                "false_positives": [],
                "false_negatives": sorted(snippet["expected_params"]),
                "precision": 0.0,
                "recall": 0.0,
                "f1": 0.0,
                "yaml_valid": False,
            }
            error_count += 1
        else:
            scores = score_response(
                api_result["response_text"], snippet["expected_params"]
            )

        snippet_result = {
            "snippet_id": snippet["id"],
            "snippet_title": snippet["title"],
            **api_result,
            **scores,
        }
        model_result["snippets"].append(snippet_result)

        total_precision += scores["precision"]
        total_recall += scores["recall"]
        total_f1 += scores["f1"]
        total_latency += api_result["latency_seconds"]
        total_input_tokens += api_result["input_tokens"]
        total_output_tokens += api_result["output_tokens"]
        if scores["yaml_valid"]:
            yaml_valid_count += 1

        # Rate-limit delay between requests
        if i < n - 1:
            time.sleep(delay_between)

    model_result["aggregate"] = {
        "avg_precision": round(total_precision / n, 4) if n else 0,
        "avg_recall": round(total_recall / n, 4) if n else 0,
        "avg_f1": round(total_f1 / n, 4) if n else 0,
        "total_latency_seconds": round(total_latency, 3),
        "avg_latency_seconds": round(total_latency / n, 3) if n else 0,
        "total_input_tokens": total_input_tokens,
        "total_output_tokens": total_output_tokens,
        "yaml_valid_rate": round(yaml_valid_count / n, 4) if n else 0,
        "error_count": error_count,
        "snippets_tested": n,
    }

    return model_result


# ---------------------------------------------------------------------------
# Run all models
# ---------------------------------------------------------------------------

def run_all_models(
    models: list[ModelConfig],
    snippets: list[dict] | None = None,
    temperature: float = 0.3,
    max_tokens: int = 4096,
    timeout: float = 120.0,
    delay_between: float = 2.0,
    delay_between_models: float = 5.0,
) -> list[dict]:
    """Run every model in the list and return list of results."""
    results = []
    for i, model in enumerate(models):
        result = run_model(
            model,
            snippets=snippets,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
            delay_between=delay_between,
        )
        results.append(result)
        if i < len(models) - 1:
            time.sleep(delay_between_models)
    return results
