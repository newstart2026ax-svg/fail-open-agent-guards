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


CASES = [
    ("1. Policy hook errors", case_hook_error),
    ("2. Policy hook times out", case_hook_timeout),
    ("3. Approval not bound to exact action", case_approval_not_bound),
    ("4. Expired approval honored", case_expired_approval),
    ("5. Single-use approval replayed", case_replayed_approval),
    ("6. Duplicate approval IDs share one answer", case_duplicate_approval_ids),
    ("7. Scope widening (1 approved, 273 executed)", case_scope_widening),
]
