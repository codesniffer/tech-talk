"""Small deterministic ACP peer. Only the methods used by this lab."""
import csv
import json
import sys


def compare():
    def invoices(path):
        rows = {}
        total = 0
        with open(path, newline="", encoding="utf-8") as stream:
            for row in csv.DictReader(stream):
                key = row["vendor"], row["invoice"]
                amount = int(row["amount"])
                total += amount
                rows.setdefault(key, []).append(amount)
        return total, rows

    register, expected = invoices("register.csv")
    weekly, observed = invoices("weekly.csv")
    summary = [f"Weekly ${weekly:,} · Register ${register:,} · Gap ${weekly-register:,}"]
    for vendor, number in sorted(expected.keys() | observed.keys()):
        key = vendor, number
        ref, actual = expected.get(key, []), observed.get(key, [])
        if len(ref) != 1 or not actual or len(set(ref + actual)) != 1:
            summary.append(f"Review {vendor} {number}: register {ref}, weekly {actual}")
        elif len(actual) > 1:
            extra = sum(actual) - ref[0]
            summary.append(f"{vendor} invoice {number} appears {len(actual)} times (+${extra:,}).")
    return "\n".join(summary)


def send(**fields):
    print(json.dumps({"jsonrpc": "2.0", **fields}), flush=True)


def update(event, **fields):
    send(method="session/update", params={"sessionId": "s-friday",
         "update": {"sessionUpdate": event, **fields}})


def main():
    turn = None
    permission = 90
    for line in sys.stdin:
        msg = json.loads(line)
        method, ident = msg.get("method"), msg.get("id")
        if method == "initialize":
            send(id=ident, result={"protocolVersion": 1, "agentCapabilities": {}, "authMethods": []})
        elif method == "session/new":
            send(id=ident, result={"sessionId": "s-friday"})
        elif method == "session/prompt":
            turn = ident
            question = msg["params"]["prompt"][0]["text"].lower()
            permission += 1
            tool = {"toolCallId": f"cmp-{permission-90}", "title": "Read register.csv and weekly.csv"}
            update("tool_call", **tool, kind="read", status="pending")
            send(id=permission, method="session/request_permission", params={
                "sessionId": "s-friday", "toolCall": tool, "options": [
                    {"optionId": "once", "name": "Allow once", "kind": "allow_once"},
                    {"optionId": "no", "name": "Reject", "kind": "reject_once"}]})
        elif method == "session/cancel" and turn is not None:
            send(id=turn, result={"stopReason": "cancelled"})
            turn = None
        elif method is None and ident == permission and turn is not None:
            choice = msg["result"]["outcome"]
            allowed = choice == {"outcome": "selected", "optionId": "once"}
            text = compare() if allowed else "Read declined. No files opened."
            if allowed and "west" in question:
                text += "\nWest and North each use 1042. Match on vendor and invoice together."
            if allowed and "test" in question:
                text += "\nTest the sample: count North once, keep West, and expect $48,000 including South."
            update("tool_call_update", toolCallId=tool["toolCallId"],
                   status="completed" if allowed else "failed")
            update("agent_message_chunk", content={"type": "text", "text": text})
            send(id=turn, result={"stopReason": "end_turn"})
            turn = None


if __name__ == "__main__":
    main()
