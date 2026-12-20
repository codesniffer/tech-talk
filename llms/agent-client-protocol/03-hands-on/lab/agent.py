"""Small deterministic ACP peer. Only the methods used by this lab."""
import csv
import json
import sys
import zipfile

DAYS = ("Friday", "Saturday", "Sunday")
PLAN = "dhaka-plan.docx"


def plan(swap=False):
    """Group saved places by area, one area per day, and respect closing days."""
    areas, seen, notes = {}, set(), []
    with open("saved-places.csv", newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            name = row["place"].strip()
            if name in seen:
                notes.append(f"{name} is listed twice in saved places. Kept once.")
                continue
            seen.add(name)
            areas.setdefault(row["area"].strip(), []).append((name, row["closed_on"].strip()))
    order = list(areas)[:len(DAYS)]
    if swap and len(order) == 3:
        order[1], order[2] = order[2], order[1]
    days = {day: [] for day in DAYS}
    for day, area in zip(DAYS, order):
        for name, closed in areas[area]:
            if closed == day:
                other = next(d for d in DAYS if d != closed)
                days[other].append(name)
                notes.append(f"{name} is closed on {closed}. Moved to {other}.")
            else:
                days[day].append(name)
    lines = []
    for number, day in enumerate(DAYS, 1):
        area = order[number - 1] if number <= len(order) else "Free day"
        lines.append(f"Day {number} · {day} · {area}: " + (", ".join(days[day]) or "rest"))
    return lines, notes


def save(lines):
    """Write a minimal Word document with the standard library only."""
    body = "".join(f"<w:p><w:r><w:t>{line}</w:t></w:r></w:p>"
                   .replace("&", "&amp;") for line in ["Dhaka weekend", *lines])
    ns = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    with zipfile.ZipFile(PLAN, "w") as doc:
        doc.writestr("[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        doc.writestr("_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="r1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        doc.writestr("word/document.xml",
            f'<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="{ns}"><w:body>{body}</w:body></w:document>')


def send(**fields):
    print(json.dumps({"jsonrpc": "2.0", **fields}), flush=True)


def update(event, **fields):
    send(method="session/update", params={"sessionId": "s-dhaka",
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
            send(id=ident, result={"sessionId": "s-dhaka"})
        elif method == "session/prompt":
            turn = ident
            question = msg["params"]["prompt"][0]["text"].lower()
            permission += 1
            tool = {"toolCallId": f"save-{permission-90}", "title": f"Save {PLAN}"}
            update("tool_call", **tool, kind="edit", status="pending")
            send(id=permission, method="session/request_permission", params={
                "sessionId": "s-dhaka", "toolCall": tool, "options": [
                    {"optionId": "allow-once", "name": "Allow once", "kind": "allow_once"},
                    {"optionId": "reject-once", "name": "Reject", "kind": "reject_once"}]})
        elif method == "session/cancel" and turn is not None:
            send(id=turn, result={"stopReason": "cancelled"})
            turn = None
        elif method is None and ident == permission and turn is not None:
            choice = msg["result"]["outcome"]
            allowed = choice == {"outcome": "selected", "optionId": "allow-once"}
            if allowed:
                lines, notes = plan(swap="swap" in question)
                save(lines)
                text = "\n".join(lines + notes + [f"Saved to {PLAN}."])
            else:
                text = "Save declined. No file written."
            update("tool_call_update", toolCallId=tool["toolCallId"],
                   status="completed" if allowed else "failed")
            update("agent_message_chunk", content={"type": "text", "text": text})
            send(id=turn, result={"stopReason": "end_turn"})
            turn = None


if __name__ == "__main__":
    main()
