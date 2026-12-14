#!/usr/bin/env python3
"""
Dynamic Model Router CLI Utility for Multi-Model & Multi-Mode Orchestration.
Manages abstract model tiers (REASONING_POWER, BALANCED_WORKER, FAST_VERIFIER)
and maps them to concrete tool settings and adapter flags.
"""

import sys
import os
import json
import argparse

REGISTRY_FILENAME = "model_tier_registry.json"

def find_registry_file():
    # Search paths: current dir, script dir parent, repo root
    search_paths = [
        os.path.join(os.getcwd(), REGISTRY_FILENAME),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), REGISTRY_FILENAME),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", REGISTRY_FILENAME),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ai_autonomous_sdd", REGISTRY_FILENAME),
    ]
    for path in search_paths:
        if os.path.exists(path):
            return os.path.abspath(path)
    return None

def load_registry():
    path = find_registry_file()
    if not path or not os.path.exists(path):
        # Fallback default registry in memory
        return {
            "abstract_tiers": {
                "REASONING_POWER": {"antigravity_model": "pro", "canonical_model": "gemini-3.6-pro"},
                "BALANCED_WORKER": {"antigravity_model": "flash", "canonical_model": "gemini-3.5-flash"},
                "FAST_VERIFIER": {"antigravity_model": "flash_lite", "canonical_model": "gemini-3.5-flash-lite"}
            },
            "tool_adapters": {
                "antigravity": {"REASONING_POWER": "pro", "BALANCED_WORKER": "flash", "FAST_VERIFIER": "flash_lite"}
            },
            "escalation_policy": {"max_worker_retries": 2, "escalate_target_tier": "REASONING_POWER"}
        }
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)

def save_registry(data):
    path = find_registry_file()
    if not path:
        path = os.path.join(os.getcwd(), REGISTRY_FILENAME)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)
    print(f"Registry updated at: {path}")

def cmd_get_tier(args):
    registry = load_registry()
    tier = args.tier.upper()
    tool = args.tool.lower() if args.tool else "antigravity"

    if tool in registry.get("tool_adapters", {}):
        adapter_mapping = registry["tool_adapters"][tool]
        if tier in adapter_mapping:
            print(adapter_mapping[tier])
            return

    abstract_tiers = registry.get("abstract_tiers", {})
    if tier in abstract_tiers:
        print(abstract_tiers[tier].get("antigravity_model", "pro"))
    else:
        print(f"Unknown tier: {tier}", file=sys.stderr)
        sys.exit(1)

def cmd_evaluate_retry(args):
    registry = load_registry()
    retry_count = args.retry_count
    current_tier = args.current_tier.upper()
    
    max_retries = registry.get("escalation_policy", {}).get("max_worker_retries", 2)
    escalate_target = registry.get("escalation_policy", {}).get("escalate_target_tier", "REASONING_POWER")

    if retry_count >= max_retries and current_tier != escalate_target:
        print(f"ESCALATE:{escalate_target}")
    else:
        print(f"RETAIN:{current_tier}")

def cmd_list_tiers(args):
    registry = load_registry()
    print("=== ABSTRACT MODEL TIER REGISTRY ===")
    for tier, info in registry.get("abstract_tiers", {}).items():
        print(f"Tier: {tier}")
        print(f"  Description: {info.get('description', 'N/A')}")
        print(f"  Antigravity Alias: {info.get('antigravity_model')}")
        print(f"  Canonical Model: {info.get('canonical_model')}")
        print(f"  Fallback Model: {info.get('fallback_model')}")
        print()

def cmd_retier(args):
    registry = load_registry()
    tier = args.tier.upper()
    new_model = args.new_model
    alias = args.alias

    if tier not in registry.get("abstract_tiers", {}):
        registry["abstract_tiers"][tier] = {}

    registry["abstract_tiers"][tier]["canonical_model"] = new_model
    if alias:
        registry["abstract_tiers"][tier]["antigravity_model"] = alias
    registry["last_updated"] = args.date or "2026-09-24"

    save_registry(registry)
    print(f"Successfully re-tiered {tier} -> Canonical: '{new_model}' (Alias: '{alias or 'unchanged'}')")

def main():
    parser = argparse.ArgumentParser(description="Model Router CLI Utility for Multi-Model Delegation")
    subparsers = parser.add_subparsers(dest="command", help="Subcommand to execute")

    # get-tier
    p_get = subparsers.add_parser("get-tier", help="Get model identifier for a given tier")
    p_get.add_argument("tier", help="Abstract Tier (REASONING_POWER, BALANCED_WORKER, FAST_VERIFIER)")
    p_get.add_argument("--tool", default="antigravity", help="Target AI tool (antigravity, aider, opencode, claude_code)")
    p_get.set_defaults(func=cmd_get_tier)

    # evaluate-retry
    p_eval = subparsers.add_parser("evaluate-retry", help="Evaluate if task should escalate tier on retry")
    p_eval.add_argument("--retry-count", type=int, required=True, help="Number of failed retries")
    p_eval.add_argument("--current-tier", default="BALANCED_WORKER", help="Current execution tier")
    p_eval.set_defaults(func=cmd_evaluate_retry)

    # list-tiers
    p_list = subparsers.add_parser("list-tiers", help="List all abstract model tiers and active models")
    p_list.set_defaults(func=cmd_list_tiers)

    # retier
    p_retier = subparsers.add_parser("retier", help="Re-tier a model tier to a new model for future-proofing")
    p_retier.add_argument("tier", help="Tier to update (REASONING_POWER, BALANCED_WORKER, FAST_VERIFIER)")
    p_retier.add_argument("new_model", help="New model identifier (e.g. gemini-4-pro)")
    p_retier.add_argument("--alias", help="Antigravity subagent alias (pro, flash, flash_lite)")
    p_retier.add_argument("--date", help="ISO date string")
    p_retier.set_defaults(func=cmd_retier)

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(1)

    args.func(args)

if __name__ == "__main__":
    main()
