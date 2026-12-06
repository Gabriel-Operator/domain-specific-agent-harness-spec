#!/usr/bin/env python3
"""Run this playbook's guardrails (references/guardrails.json) against a result, in any client.

Standard library only (Python 3.8+). Gabriel runs the same guardrails between steps; outside Gabriel this script is how
they still apply:

- `check` guardrails are fixed checks. This script runs them and fails when one does.
- `rule` and `judge` guardrails need judgement. This script prints them so the agent reviews its own result against
  each one, scores every judge rubric from 0 to 100 and fixes the result when a score is below its threshold.

  python3 agent/deliver/processing/scripts/check_guardrails.py --result brand-identity/brand-creative-brief.json
  python3 agent/deliver/processing/scripts/check_guardrails.py --result brand-identity/brand.json --step brand   # one step, as Gabriel does
"""
import argparse
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))
EVERY_STEP, FINAL, ALL = "*", "final", "all"


def present(value, field):
    for part in field.split("."):
        if isinstance(value, dict) and part in value:
            value = value[part]
        else:
            return False
    return value not in (None, "", [], {})


def applies(guardrail, step):
    if step == ALL:
        return True
    steps = guardrail.get("steps") or [FINAL]
    return step in steps or (step != FINAL and EVERY_STEP in steps)


def main():
    parser = argparse.ArgumentParser(description="Run references/guardrails.json against a result.",
                                     epilog="Exit codes: 0 every fixed check passed, 1 a fixed check failed, 2 wrong arguments.")
    parser.add_argument("--result", required=True, help="The result to check: a JSON file, or a text file.")
    parser.add_argument("--step", default=ALL, help="Which step produced the result: a step id, final, or all (default) to check a finished run against every guardrail.")
    # Gabriel used to keep guardrails in gabriel/guardrails.json; a folder exported before the move still has them there.
    default = os.path.join(ROOT, "references", "guardrails.json")
    if not os.path.exists(default):
        default = os.path.join(ROOT, "gabriel", "guardrails.json")
    parser.add_argument("--guardrails", default=default, help=argparse.SUPPRESS)
    args = parser.parse_args()
    try:
        with open(args.guardrails, encoding="utf-8") as handle:
            spec = json.load(handle)
        with open(args.result, encoding="utf-8") as handle:
            text = handle.read()
    except (OSError, ValueError) as error:
        sys.exit("error: %s" % error)
    try:
        result = json.loads(text)
    except ValueError:
        result = None
    haystack = (json.dumps(result, ensure_ascii=False) if result is not None else text).lower()
    rows = [row for row in spec.get("guardrails", []) if applies(row, args.step)]
    failed = False
    print("Guardrails for step %s of %s:" % (args.step, os.path.basename(ROOT)))
    for row in rows:
        if row["kind"] != "check":
            continue
        check = row["check"]
        if check["type"] == "output_present":
            ok = result is not None and present(result, check["field"])
        elif check["type"] == "output_contains":
            ok = check["value"].lower() in haystack
        else:
            ok = check["value"].lower() not in haystack
        print("%s  %s" % ("PASS" if ok else "FAIL", row["title"]))
        if not ok and row.get("onFail", "retry") != "warn":
            failed = True
    review = [row for row in rows if row["kind"] in ("rule", "judge")]
    if review:
        print("\nReview the result against each of these yourself, as an independent judge would, before you show it:")
        for row in review:
            if row["kind"] == "rule":
                verb = "Required" if row["rule"] == "require" else "Prohibited"
                print("- [%s] %s. %s: %s" % (row["id"], row["title"], verb, row["instruction"]))
            else:
                print("- [%s] %s: score 0-100, pass at %d or more. %s" % (row["id"], row["title"], row.get("threshold", 70), row["rubric"]))
        print("\nIf a rule is broken or a score is below its threshold, fix the result and run the check again. Say which guardrails you reviewed and their scores when you present the result.")
    if failed:
        print("\nA fixed check failed. Fix the result before showing it.")
        sys.exit(1)


if __name__ == "__main__":
    main()
