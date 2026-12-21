"""Small deterministic ACP agent. Only the methods this lab uses.

It works on the files in its working folder, like a real agent: it reads
saved-places.csv, writes dhaka-plan.docx, and reads that file back when asked
to change the plan. It keeps no memory outside its own session.

Run with --ask to make it ask permission before it saves (used by the tests).
"""
import csv
import json
import re
import secrets
import sys
import zipfile
from xml.sax.saxutils import escape, unescape

DAYS = ("Friday", "Saturday", "Sunday")
PLACES, PLAN = "saved-places.csv", "dhaka-plan.docx"
NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
ASK = "--ask" in sys.argv
HELP = ("I'm the simulator, so I only know a few requests:\n"
        "· Plan the weekend\n· Swap day 2 and day 3\n· What did I ask you before?")


def plan():
    """Group saved places by area, one area per day, and respect closing days."""
    areas, seen, notes = {}, set(), []
    with open(PLACES, newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            name = row["place"].strip()
            if name in seen:
                notes.append(f"{name} is listed twice in saved places. Kept once.")
                continue
            seen.add(name)
            areas.setdefault(row["area"].strip(), []).append((name, row["closed_on"].strip()))
    order = list(areas)[:len(DAYS)]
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
    body = "".join(f"<w:p><w:r><w:t>{escape(line)}</w:t></w:r></w:p>" for line in ["Dhaka weekend", *lines])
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
            f'<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="{NS}"><w:body>{body}</w:body></w:document>')


def load():
    """Read the day lines back out of dhaka-plan.docx, whoever wrote it."""
    with zipfile.ZipFile(PLAN) as doc:
        xml = doc.read("word/document.xml").decode("utf-8")
    paragraphs = ["".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", p)) for p in re.findall(r"<w:p[ >].*?</w:p>", xml, re.S)]
    lines = [unescape(p) for p in paragraphs if re.match(r"Day \d", unescape(p))]
    if not lines:
        raise ValueError("no day lines")
    return lines


def send(**fields):
    print(json.dumps({"jsonrpc": "2.0", **fields}), flush=True)


class Session:
    def __init__(self):
        self.id = "sim-" + secrets.token_hex(4)
        self.asked = []          # this session's own memory, nothing else
        self.turn = None
        self.tools = 0
        self.waiting = None      # (permission id, tool id, lines, reply) while --ask waits

    def update(self, event, **fields):
        send(method="session/update", params={"sessionId": self.id, "update": {"sessionUpdate": event, **fields}})

    def tool(self, title, kind):
        self.tools += 1
        tool_id = f"{kind}-{self.tools}"
        self.update("tool_call", toolCallId=tool_id, title=title, kind=kind, status="pending")
        return tool_id

    def done(self, tool_id, ok=True):
        self.update("tool_call_update", toolCallId=tool_id, status="completed" if ok else "failed")

    def say(self, text):
        # Stream the answer one line at a time, as a real agent streams it in pieces.
        lines = text.split("\n")
        for i, line in enumerate(lines):
            piece = line + ("\n" if i < len(lines) - 1 else "")
            self.update("agent_message_chunk", content={"type": "text", "text": piece})

    def finish(self, reason="end_turn"):
        send(id=self.turn, result={"stopReason": reason})
        self.turn = None

    def prompt(self, ident, text):
        self.turn = ident
        earlier = list(self.asked)
        self.asked.append(text)
        q = text.lower()
        if "before" in q or "remember" in q or "earlier" in q:
            if earlier:
                self.say("In this conversation you asked me:\n" + "\n".join(f"· {t}" for t in earlier))
            else:
                self.say("This is a new conversation, so I have no earlier messages. "
                         "I don't know what you asked other agents. I can read the files in the folder.")
            return self.finish()
        if "swap" in q:
            read = self.tool(f"Read {PLAN}", "read")
            try:
                lines = load()
            except (OSError, KeyError, ValueError, zipfile.BadZipFile):
                self.done(read, ok=False)
                self.say(f"I couldn't read a plan from {PLAN}. Ask an agent to plan the weekend first.")
                return self.finish()
            self.done(read)
            if len(lines) < 3:
                self.say(f"{PLAN} has fewer than three days, so there is nothing to swap.")
                return self.finish()
            # Keep "Day N · weekday" and swap what is planned on days 2 and 3.
            head = [line.split(" · ", 2)[:2] for line in lines]
            tail = [line.split(" · ", 2)[2] for line in lines]
            tail[1], tail[2] = tail[2], tail[1]
            lines = [" · ".join([*h, t]) for h, t in zip(head, tail)]
            return self.write(lines, ["Swapped day 2 and day 3."])
        if "plan" in q:
            read = self.tool(f"Read {PLACES}", "read")
            try:
                lines, notes = plan()
            except (OSError, KeyError, csv.Error):
                self.done(read, ok=False)
                self.say(f"I couldn't read {PLACES}. Check that it is in the folder.")
                return self.finish()
            self.done(read)
            return self.write(lines, notes)
        self.say(HELP)
        self.finish()

    def write(self, lines, notes):
        tool_id = self.tool(f"Write {PLAN}", "edit")
        reply = "\n".join(lines + notes + [f"Saved to {PLAN}."])
        if ASK:
            ident = 90 + self.tools
            self.waiting = (ident, tool_id, lines, reply)
            send(id=ident, method="session/request_permission", params={
                "sessionId": self.id, "toolCall": {"toolCallId": tool_id, "title": f"Write {PLAN}"},
                "options": [{"optionId": "allow-once", "name": "Allow once", "kind": "allow_once"},
                            {"optionId": "reject-once", "name": "Reject", "kind": "reject_once"}]})
            return
        save(lines)
        self.done(tool_id)
        self.say(reply)
        self.finish()

    def answer(self, ident, result):
        if not self.waiting or ident != self.waiting[0] or self.turn is None:
            return
        _, tool_id, lines, reply = self.waiting
        self.waiting = None
        allowed = result.get("outcome") == {"outcome": "selected", "optionId": "allow-once"}
        if allowed:
            save(lines)
        self.done(tool_id, ok=allowed)
        self.say(reply if allowed else "Save declined. No file written.")
        self.finish()

    def cancel(self):
        if self.turn is not None:
            self.waiting = None
            self.finish("cancelled")


def main():
    session = Session()
    for line in sys.stdin:
        msg = json.loads(line)
        method, ident = msg.get("method"), msg.get("id")
        if method == "initialize":
            send(id=ident, result={"protocolVersion": 1, "agentCapabilities": {}, "authMethods": [],
                                   "agentInfo": {"name": "techtalk-simulator", "title": "Simulator", "version": "2.0"}})
        elif method == "session/new":
            send(id=ident, result={"sessionId": session.id})
        elif method == "session/prompt":
            session.prompt(ident, msg["params"]["prompt"][0]["text"])
        elif method == "session/cancel":
            session.cancel()
        elif method is None and ident is not None:
            session.answer(ident, msg.get("result", {}))
        elif ident is not None:
            send(id=ident, error={"code": -32601, "message": "Method not found"})


if __name__ == "__main__":
    main()
