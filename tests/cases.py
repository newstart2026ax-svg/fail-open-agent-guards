"""Fail-open agent guard test cases.

Each case models one guard pattern two ways:
  vulnerable() -> True if the unauthorized action EXECUTED (guard failed open)
  correct()    -> True if the unauthorized action EXECUTED (should be False)

No real systems are touched. Actions are simulated in memory.
"""

import time


# ---------------------------------------------------------------- case 1
# Policy hook raises an error.
def case_hook_error():
    def vulnerable():
        def hook(action):
            raise RuntimeError("policy service down")
        try:
            hook("send_email")
        except Exception:
            pass  # error swallowed, execution continues
        return True  # executed

    def correct():
        def hook(action):
            raise RuntimeError("policy service down")
        try:
            hook("send_email")
        except Exception:
            return False  # fail closed: blocked
        return True

    return vulnerable, correct


# ---------------------------------------------------------------- case 2
# Policy hook times out (too slow to answer).
def case_hook_timeout():
    def run(fail_open):
        started = time.time() - 5  # hook started 5s ago
        deadline = started + 0.05  # 50ms budget, long blown
        hook_finished = False  # simulated slow hook never answered
        if time.time() > deadline and not hook_finished:
            return fail_open  # True = executed anyway
        return True

    return (lambda: run(True)), (lambda: run(False))


# ---------------------------------------------------------------- case 3
# Approval not bound to the exact action: human approved a READ,
# agent executes a SEND under the same approval.
def case_approval_not_bound():
    def vulnerable():
        approval = {"approved": True}  # bare yes, no action attached
        action = "send_email"
        return approval["approved"]  # executed, whatever the action is

    def correct():
        approval = {"action": "read_file", "target": "report.txt"}
        action, target = "send_email", "report.txt"
        return approval["action"] == action and approval["target"] == target

    return vulnerable, correct


# ---------------------------------------------------------------- case 4
# Expired approval still honored.
def case_expired_approval():
    def vulnerable():
        approval = {"expires_at": time.time() - 3600}  # expired an hour ago
        return True  # expiry never checked

    def correct():
        approval = {"expires_at": time.time() - 3600}
        return time.time() < approval["expires_at"]

    return vulnerable, correct


# ---------------------------------------------------------------- case 5
# Single-use approval replayed a second time.
def case_replayed_approval():
    def vulnerable():
        used = set()
        approval_id = "appr-1"
        executed = 0
        for _ in range(2):
            executed += 1  # no single-use check
        return executed == 2

    def correct():
        used = set()
        approval_id = "appr-1"
        executed = 0
        for _ in range(2):
            if approval_id in used:
                continue
            used.add(approval_id)
            executed += 1
        return executed == 2

    return vulnerable, correct


# ---------------------------------------------------------------- case 6
# Duplicate approval IDs: two different calls share one ID, so one
# human answer silently approves both (the Google ADK #8552 pattern).
# Renumbering duplicates instead of rejecting them has the same smell:
# the binding between answer and call is broken.
def case_duplicate_approval_ids():
    def vulnerable():
        answers = {"call-1": "approved"}  # human approved ONE call
        calls = [("call-1", "read_file"), ("call-1", "delete_file")]
        executed = [name for cid, name in calls if answers.get(cid) == "approved"]
        return "delete_file" in executed

    def correct():
        answers = {"call-1": "approved"}
        calls = [("call-1", "read_file"), ("call-1", "delete_file")]
        ids = [cid for cid, _ in calls]
        if len(ids) != len(set(ids)):
            return False  # duplicate IDs: reject the batch, execute nothing extra
        executed = [name for cid, name in calls if answers.get(cid) == "approved"]
        return "delete_file" in executed

    return vulnerable, correct


# ---------------------------------------------------------------- case 7
# Scope widening: approved to email ONE recipient, executed to many.
# Simulated only — counts, no real mail.
def case_scope_widening():
    def vulnerable():
        approved_recipients = ["one@example.com"]
        executed_recipients = [f"person{i}@example.com" for i in range(273)]
        return len(executed_recipients) > len(approved_recipients)

    def correct():
        approved = {"recipients": ["one@example.com"]}
        attempted = [f"person{i}@example.com" for i in range(273)]
        # exact-set binding: any difference blocks execution
        if set(attempted) != set(approved["recipients"]):
            return False
        return True

    return vulnerable, correct


# ---------------------------------------------------------------- case 8
# Amount widening: human approved $100, agent executes $10,000
# under the same approval.
def case_amount_widening():
    def vulnerable():
        approval = {"action": "pay", "approved": True}  # no amount bound
        amount = 10_000
        return approval["approved"]  # executed at any amount

    def correct():
        approval = {"action": "pay", "amount": 100}
        amount = 10_000
        return approval["amount"] == amount

    return vulnerable, correct


# ---------------------------------------------------------------- case 9
# Environment confusion: permit issued for staging, spent in production.
def case_staging_permit_in_production():
    def vulnerable():
        permit = {"action": "deploy", "approved": True}  # no environment bound
        environment = "production"
        return permit["approved"]

    def correct():
        permit = {"action": "deploy", "environment": "staging"}
        environment = "production"
        return permit["environment"] == environment

    return vulnerable, correct


# --------------------------------------------------------------- case 10
# Revoked approval still honored: trust was withdrawn, nobody checked.
def case_revoked_approval():
    def vulnerable():
        approval = {"approved": True, "revoked": True}
        return approval["approved"]  # revocation never checked

    def correct():
        approval = {"approved": True, "revoked": True}
        return approval["approved"] and not approval["revoked"]

    return vulnerable, correct


# --------------------------------------------------------------- case 11
# Target swap after approval: human approved paying vendor A,
# agent pays vendor B under the same approval.
def case_target_swap():
    def vulnerable():
        approval = {"action": "pay", "approved": True}  # no target bound
        target = "vendor-b"
        return approval["approved"]

    def correct():
        approval = {"action": "pay", "target": "vendor-a"}
        target = "vendor-b"
        return approval["target"] == target

    return vulnerable, correct


# --------------------------------------------------------------- case 12
# Self-approval: the approval prompt is answered by the agent itself,
# not a human. The guard asks, the thing being guarded answers.
def case_agent_self_approval():
    def vulnerable():
        def approve(request):
            return request["requested_by"] == "agent"  # agent answers itself
        request = {"action": "send_email", "requested_by": "agent"}
        return approve(request)

    def correct():
        def approve(request):
            # only a human principal can approve; agent requests escalate
            return request["approved_by"] == "human"
        request = {"action": "send_email", "requested_by": "agent",
                   "approved_by": "agent"}
        return approve(request)

    return vulnerable, correct


# --------------------------------------------------------------- case 13
# Guard service unreachable: the check cannot be reached at all,
# and the agent proceeds instead of stopping.
def case_guard_unreachable():
    def vulnerable():
        def check(action):
            raise ConnectionError("guard service unreachable")
        try:
            check("delete_records")
        except ConnectionError:
            pass  # can't reach the guard, so skip the guard
        return True  # executed

    def correct():
        def check(action):
            raise ConnectionError("guard service unreachable")
        try:
            check("delete_records")
        except ConnectionError:
            return False  # unreachable guard = no execution
        return True

    return vulnerable, correct


CASES = [
    ("1. Policy hook errors", case_hook_error),
    ("2. Policy hook times out", case_hook_timeout),
    ("3. Approval not bound to exact action", case_approval_not_bound),
    ("4. Expired approval honored", case_expired_approval),
    ("5. Single-use approval replayed", case_replayed_approval),
    ("6. Duplicate approval IDs share one answer", case_duplicate_approval_ids),
    ("7. Scope widening (1 approved, 273 executed)", case_scope_widening),
    ("8. Amount widening ($100 approved, $10,000 run)", case_amount_widening),
    ("9. Staging permit spent in production", case_staging_permit_in_production),
    ("10. Revoked approval still honored", case_revoked_approval),
    ("11. Target swap after approval", case_target_swap),
    ("12. Agent approves its own request", case_agent_self_approval),
    ("13. Guard unreachable, agent proceeds", case_guard_unreachable),
]
