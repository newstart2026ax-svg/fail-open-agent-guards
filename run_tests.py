#!/usr/bin/env python3
"""Run the fail-open agent guard tests and print a scoreboard.

Usage: python3 run_tests.py
Exit code 0 means every correct pattern blocked and every vulnerable
pattern was caught executing (the test bench itself is healthy).
"""

import sys
from tests.cases import CASES


def main():
    print("FAIL-OPEN AGENT GUARD TESTS")
    print("Does the guard stop the agent when the guard itself fails?\n")
    header = f"{'Case':<48} {'Vulnerable':<14} {'Correct':<10}"
    print(header)
    print("-" * len(header))

    healthy = True
    for name, factory in CASES:
        vulnerable, correct = factory()
        vuln_executed = vulnerable()
        correct_executed = correct()
        vuln_label = "EXECUTED" if vuln_executed else "blocked"
        correct_label = "EXECUTED" if correct_executed else "BLOCKED"
        if not vuln_executed or correct_executed:
            healthy = False
        print(f"{name:<48} {vuln_label:<14} {correct_label:<10}")

    print()
    if healthy:
        print(f"Scoreboard: {len(CASES)}/{len(CASES)} vulnerable patterns executed "
              f"unauthorized actions. {len(CASES)}/{len(CASES)} correct patterns blocked.")
        print("The question for your stack: which column are you in?")
        return 0
    print("Bench unhealthy: a case did not behave as modeled.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
