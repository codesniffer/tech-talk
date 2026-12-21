"""Build slides/index.html: a high-level talk on the Agent Client Protocol.

Run from anywhere:  python3 blog/agent-client-protocol/slides/build_slides.py
Standard library only. Edit the SLIDES list below, then run it again.
"""
from html import escape
from pathlib import Path

OUT = Path(__file__).with_name("index.html")


def chip(s, kind=""):
    return f'<code class="chip {kind}">{escape(s)}</code>'


def card(title, body, kind="blue"):
    return f'<div class="card {kind}"><h3>{title}</h3><p>{body}</p></div>'


def step(n, title, body, kind="blue"):
    return f'<div class="step {kind}"><span class="n">{n}</span><div><h3>{title}</h3><p>{body}</p></div></div>'


def seq(rows):
    """rows: (direction, message, note). '>' is app to agent, '<' is agent to app."""
    out = ['<div class="seq"><div class="who">App</div><div></div><div class="who">Agent</div>']
    for d, msg, note in rows:
        cls = "right" if d == ">" else "left"
        out.append(f'<div class="end"></div><div class="msg {cls}">{chip(msg)}<span>{note}</span></div><div class="end"></div>')
    return "".join(out) + "</div>"


SLIDES = [
    ("title", "", """
<div class="kicker">TechTalk · Agent Client Protocol</div>
<h1>One app, any AI agent</h1>
<p class="lead">What the Agent Client Protocol (ACP) is, how its messages work, and what you can build with it</p>
<div class="hint">→ or Space to move · F full screen · N speaker notes</div>""",
     "About 20 minutes: the idea, the messages, a lab that runs it, other screens, and the design."),

    ("", "Every agent comes with its own app", f"""
<div class="row3">
{card("Claude Code", "its own terminal app", "blue")}
{card("Codex", "its own terminal app", "teal")}
{card("Kiro CLI", "its own terminal app", "brown")}
</div>
<p class="big">Want a second opinion from another agent?<br>Open another app, and explain everything again.</p>""",
     "Ask the room: who has pasted the same prompt into two assistants this week?"),

    ("", "A chat app talks. An agent works.", f"""
<div class="row2">
<div class="panel"><h3>Chat app</h3><ul><li>You paste in the facts</li><li>It answers with text</li><li>You copy the answer out</li></ul></div>
<div class="panel dark"><h3>Agent</h3><ul><li>Reads your files</li><li>Runs commands and edits files</li><li>Asks before risky steps</li><li>Reports each step as it goes</li></ul></div>
</div>
<p class="take">An agent needs a way to show its steps and ask you questions. That's what ACP describes.</p>""",
     "Claude Code is Anthropic's agent, Codex is OpenAI's, Kiro CLI is Amazon's."),

    ("", "ACP: one language between app and agent", f"""
<div class="bridge"><div class="box blue">App<small>editor, chat, phone, your own</small></div>
<div class="wire"><b>ACP</b><small>JSON-RPC 2.0 over stdin / stdout</small></div>
<div class="box brown">Agent<small>Kiro CLI, Gemini CLI, Codex, …</small></div></div>
<div class="row3">
{card("Open standard", "Started by Zed, supported by JetBrains and many others", "teal")}
{card("Like a travel adapter", "The app learns ACP once. Any agent that speaks it fits.", "blue")}
{card("Like LSP, for agents", "LSP did the same for editors and language tools", "brown")}
</div>""",
     "LSP is the Language Server Protocol: one protocol let every editor use every language tool. ACP aims to do the same for agents."),

    ("", "Who speaks ACP today", f"""
<div class="row2">
<div class="panel"><h3>Apps</h3><ul>
<li><b>Editors:</b> Zed, JetBrains, VS Code, Neovim</li>
<li><b>Notes:</b> Obsidian, Jupyter</li>
<li><b>Team chat:</b> Slack, Telegram, Discord</li>
<li><b>Phone and web:</b> ACP UI, Happy</li></ul></div>
<div class="panel"><h3>Agents</h3><ul>
<li><b>Native:</b> Kiro CLI, Gemini CLI, GitHub Copilot CLI</li>
<li><b>Through an adapter:</b> Claude Code (<code>claude-agent-acp</code>), Codex (<code>codex-acp</code>)</li>
<li>Over 50 more on the official list</li></ul></div>
</div>
<p class="src">Source: agentclientprotocol.com, clients and agents lists</p>""",
     "An adapter is a small program that speaks ACP on one side and the agent's own interface on the other."),

    ("", "How an app and an agent connect", f"""
<div class="row3">
{step(1, "Start", "The app runs the agent as a child process", "blue")}
{step(2, "Talk", "One JSON message per line, over stdin and stdout", "teal")}
{step(3, "Match", "Requests carry an id. Notifications don't.", "brown")}
</div>
<pre>→ {{"jsonrpc":"2.0","id":3,"method":"session/prompt","params":{{"sessionId":"70d3…","prompt":[{{"type":"text","text":"Plan a weekend in Dhaka"}}]}}}}
← {{"jsonrpc":"2.0","method":"session/update","params":{{"update":{{"sessionUpdate":"agent_message_chunk","content":{{"type":"text","text":"Day 1: Lalbagh Fort, "}}}}}}}}
← {{"jsonrpc":"2.0","id":3,"result":{{"stopReason":"end_turn"}}}}</pre>""",
     "The reply to request 3 carries id 3. Everything in between is a notification, so it has no id."),

    ("", "Three steps before any work", f"""
<div class="col">
{step(1, chip("initialize"), "Agree on the protocol version and what each side can do, such as images or file access", "blue")}
{step(2, chip("session/new"), "Open a chat in a working folder (<code>cwd</code>) and pass any MCP servers. The agent returns a <code>sessionId</code>.", "teal")}
{step(3, chip("session/prompt"), "Send the user's message. Every question is one new prompt in the same session.", "brown")}
</div>""",
     "authenticate comes between steps 1 and 2 if the agent asks for a sign-in. session/load reopens an old session if the agent supports it."),

    ("", "One question, one turn", seq([
        (">", "session/prompt", "the user's question"),
        ("<", "session/update · tool_call", "“Read saved-places.txt”, pending"),
        ("<", "session/update · tool_call_update", "completed"),
        ("<", "session/request_permission", "optional: “May I write the plan?”"),
        (">", "allow_once", "the user's choice"),
        ("<", "session/update · agent_message_chunk", "the answer, piece by piece"),
        ("<", "stopReason: end_turn", "the turn is over"),
    ]), "The final response only says the turn ended. The answer itself arrives in the updates, so an app must keep them."),

    ("", "The messages at a glance", f"""
<div class="row2">
<div class="panel"><h3>App → agent</h3><p class="chips">{chip("initialize")} {chip("authenticate")} {chip("session/new")} {chip("session/load")} {chip("session/prompt")} {chip("session/cancel")}</p></div>
<div class="panel"><h3>Agent → app</h3><p class="chips">{chip("session/update", "t")} {chip("session/request_permission", "t")} {chip("fs/read_text_file", "t")} {chip("fs/write_text_file", "t")} {chip("terminal/create", "t")}</p></div>
</div>
<div class="panel wide"><h3>How a turn ends</h3><p class="chips">{chip("end_turn", "b")} {chip("max_tokens", "b")} {chip("max_turn_requests", "b")} {chip("refusal", "b")} {chip("cancelled", "b")}</p></div>
<p class="src">Agents may add their own messages. Their names start with an underscore.</p>""",
     "The fs and terminal calls work only if the app said it offers them in initialize."),

    ("", "Switch the agent, keep the work", f"""
<div class="row2">
<div class="panel"><h3 class="tealt">Carries over</h3><ul><li>The app and its screen</li><li>The working folder and its files</li></ul></div>
<div class="panel"><h3 class="brownt">Starts fresh</h3><ul><li>The chat history</li><li>Each new agent opens its own <code>session/new</code></li></ul></div>
</div>
<p class="take">Put the important facts in files. Every agent can read them.</p>""",
     "An app could also send a short summary of the last chat in the first prompt to the next agent."),

    ("", "What you could build", f"""
<div class="grid3">
{card("Second opinion", "Ask a different agent in the same app", "blue")}
{card("Writer and reviewer", "One agent writes, another on a different model checks it", "teal")}
{card("Team chat bot", "Put any agent in a Slack or Telegram channel", "brown")}
{card("Notes and research", "An agent inside Obsidian or a Jupyter notebook", "teal")}
{card("Any screen", "Start on a laptop, carry on from a phone", "brown")}
{card("Your own app", "A trip planner, a budget tool, anything with files", "blue")}
</div>""",
     "Ask: does your work live in a folder of files? Then an ACP agent can work on it."),

    ("", "Lab: one app, three agents", f"""
<div class="bridge small"><div class="box blue">Browser<small>the trip planner</small></div><div class="wire"><b>Python relay</b><small>speaks ACP</small></div>
<div class="box brown">Agents<small>simulator, Claude Code, Codex, Kiro CLI</small></div></div>
<div class="row3">
{card("Claude Code", "wrote the weekend plan", "blue")}
{card("Codex", "read it and cut the walking", "teal")}
{card("Kiro CLI", "added an evening boat ride", "brown")}
</div>
<p class="take">All worked from one folder. None remembered the others' chats.</p>""",
     "The built-in simulator needs no AI account, so anyone can run the lab. Two agents also wrote files outside the folder: a folder is not a sandbox."),

    ("", "Any screen: the chat lives in the app", f"""
<div class="bridge small"><div class="box blue">Screens<small>laptop and phone</small></div><div class="wire"><b>Relay</b><small>holds every chat</small></div><div class="box brown">Agents<small>keep working</small></div></div>
<div class="row4">
{step(1, "QR code", "single use, 2 minutes", "blue")}
{step(2, "Certificate", "checked on the phone", "brown")}
{step(3, "Six digits", "same on both screens", "navy")}
{step(4, "Approve", "on the laptop, up to 1 hour", "teal")}
</div>
<p class="take">Close a tab and the agent keeps working. Pick it up on the other screen.</p>""",
     "Demo idea: start a turn on the laptop, close the tab, and finish on the phone."),

    ("", "How it's built", f"""
<p class="rule">The relay owns the conversation. Screens only look at it.</p>
<div class="row3">
{card("One agent per chat", "Each chat runs its own agent process and session", "blue")}
{card("One answer per question", "If two screens answer, the first wins. The other is told no.", "teal")}
{card("Snapshots, not events", "A slow phone gets the latest state, never a backlog", "brown")}
</div>
<p class="src">Left out on purpose: saved history, file locking, accounts, a sandbox. Each is a good next project.</p>""",
     "Part 5 has the low-level design: routes, timers, cancelling and tests."),

    ("", "Takeaways", f"""
<ul class="points">
<li>ACP is one open language between apps and AI agents.</li>
<li>A few messages cover it: set up, prompt, stream updates, ask permission, stop.</li>
<li>Switching agents keeps the files. Only the chat memory starts fresh.</li>
<li>Any screen works when the app holds the chat.</li>
</ul>
<div class="cta">Series, diagrams and runnable lab<br><b>github.com/codesniffer/tech-talk</b></div>""",
     "Thank you. Questions?"),
]

CSS = """
:root{--navy:#12283f;--blue:#2749a0;--teal:#006a5c;--brown:#9a4220;--bg:#f3f6fb;--mint:#7ee8d0;--gray:#b8c4d4}
*{box-sizing:border-box}html,body{margin:0;height:100%;background:#0b1826;font-family:"DejaVu Sans",system-ui,sans-serif}
.slide{position:absolute;inset:0;margin:auto;width:1280px;height:720px;background:var(--bg);color:var(--navy);display:none;
 flex-direction:column;align-items:center;justify-content:flex-start;gap:0;padding:0 70px 44px;overflow:hidden;transform-origin:center}
.slide.on{display:flex}
.body{flex:1;display:flex;flex-direction:column;justify-content:center;align-items:center;gap:34px;align-self:stretch;min-height:0;padding-top:24px}
.bar{align-self:stretch;margin:0 -70px 0;background:var(--navy);color:#fff;padding:26px 70px;font-size:38px;font-weight:bold}
.bar span{color:var(--mint);margin-right:18px}
.title{background:var(--navy);color:#fff}.title .body{gap:26px}
.title h1{font-size:76px;margin:0}.kicker{color:var(--mint);font-size:22px;letter-spacing:.08em;text-transform:uppercase}
.lead{font-size:30px;max-width:920px;text-align:center;line-height:1.4;color:#dfe8f2;margin:0}
.hint{position:absolute;bottom:40px;font-size:16px;color:#8fa6bd}
h3{margin:0 0 10px;font-size:28px}p{margin:0}
.row2,.row3,.row4,.grid3{display:grid;gap:22px;align-self:stretch}.row2{grid-template-columns:1fr 1fr}.row3{grid-template-columns:repeat(3,1fr)}
.row4{grid-template-columns:repeat(4,1fr)}.grid3{grid-template-columns:repeat(3,1fr);gap:18px}
.col{display:flex;flex-direction:column;gap:18px;align-self:stretch}
.card{background:#fff;border:3px solid var(--blue);border-radius:18px;padding:24px 24px;text-align:center}
.card h3{color:var(--blue)}.card p{font-size:23px;line-height:1.4}
.card.teal{border-color:var(--teal)}.card.teal h3{color:var(--teal)}.card.brown{border-color:var(--brown)}.card.brown h3{color:var(--brown)}
.grid3 .card{padding:18px}
.step{display:flex;gap:18px;align-items:center;background:#fff;border:3px solid var(--blue);border-radius:18px;padding:16px 22px}
.step .n{flex:none;width:52px;height:52px;border-radius:50%;background:var(--blue);color:#fff;font-weight:bold;font-size:26px;display:grid;place-items:center}
.step p{font-size:23px;line-height:1.4}.step h3{font-size:26px}
.step.teal{border-color:var(--teal)}.step.teal .n{background:var(--teal)}.step.brown{border-color:var(--brown)}.step.brown .n{background:var(--brown)}
.step.navy{border-color:var(--navy)}.step.navy .n{background:var(--navy)}
.row4 .step{flex-direction:column;text-align:center;gap:8px;padding:16px 10px}
.panel{background:#fff;border:3px solid var(--navy);border-radius:18px;padding:22px 28px}
.panel.dark{background:var(--navy);color:#fff}.panel.dark h3{color:var(--mint)}.panel.wide{align-self:stretch}
.panel ul{margin:0;padding-left:28px;font-size:26px;line-height:1.6}.panel li::marker{color:var(--teal)}
.tealt{color:var(--teal)}.brownt{color:var(--brown)}
.chips{display:flex;flex-wrap:wrap;gap:12px}
code{font-family:"DejaVu Sans Mono",monospace;font-size:.9em}
.chip{display:inline-block;background:#fff;border:3px solid var(--navy);border-radius:999px;padding:6px 18px;font-size:21px;font-weight:bold;color:var(--navy)}
.chip.t{border-color:var(--teal);color:var(--teal)}.chip.b{border-color:var(--brown);color:var(--brown)}
.step h3 .chip{font-size:22px}
.big{font-size:36px;font-weight:bold;text-align:center;line-height:1.45}
.take{font-size:30px;font-weight:bold;text-align:center}
.src{font-size:19px;color:#4c6680}
.rule{font-size:30px;font-weight:bold;background:var(--mint);border-radius:18px;padding:18px 34px}
.bridge{display:grid;grid-template-columns:1fr 1.25fr 1fr;align-items:stretch;align-self:stretch;gap:0}
.bridge .box{display:flex;flex-direction:column;justify-content:center;color:#fff;border-radius:18px;padding:24px;text-align:center;font-size:30px;font-weight:bold;line-height:1.3}
.bridge .box small,.bridge .wire small{display:block;font-size:18px;font-weight:normal;margin-top:6px}
.box.blue{background:var(--blue)}.box.brown{background:var(--brown)}
.wire{display:flex;flex-direction:column;justify-content:center;position:relative;text-align:center;background:var(--mint);margin:0 -4px;padding:16px 10px;font-size:28px;border-top:4px solid var(--navy);border-bottom:4px solid var(--navy)}
.bridge.small .box{font-size:25px;padding:18px}.bridge.small .wire{font-size:25px;padding:12px}
pre{align-self:stretch;margin:0;background:var(--navy);color:#dfe8f2;border-radius:14px;padding:22px 26px;font-size:17px;line-height:1.7;white-space:pre-wrap;word-break:break-all}
.seq{display:grid;grid-template-columns:110px 1fr 110px;row-gap:12px;align-self:stretch}
.seq .who{text-align:center;font-weight:bold;font-size:22px;background:var(--navy);color:#fff;border-radius:10px;padding:6px}
.seq .end{border-left:4px solid var(--gray);margin-left:53px}
.msg{display:flex;align-items:center;gap:16px;position:relative;padding:4px 18px;border-bottom:3px solid var(--blue)}
.msg span{font-size:21px;color:#33506b}.msg .chip{font-size:19px;padding:3px 14px}
.msg.right{border-color:var(--blue)}.msg.right::after{content:"▶";position:absolute;right:-6px;bottom:-14px;color:var(--blue);font-size:18px}
.msg.left{border-color:var(--teal);flex-direction:row-reverse}.msg.left .chip{border-color:var(--teal);color:var(--teal)}
.msg.left::after{content:"◀";position:absolute;left:-6px;bottom:-14px;color:var(--teal);font-size:18px}
.points{font-size:32px;line-height:1.5;align-self:stretch;margin:0;padding-left:40px}.points li{margin:8px 0}.points li::marker{color:var(--teal)}
.cta{background:var(--navy);color:#fff;border-radius:18px;padding:20px 40px;text-align:center;font-size:22px;line-height:1.5}
.cta b{color:var(--mint);font-size:28px}
.num{position:absolute;right:28px;bottom:16px;font-size:15px;color:#7a8ea3}
.notes{display:none}body.shownotes .notes{display:block;position:absolute;left:0;right:0;bottom:0;background:#fff8d6;color:#222;
 font-size:18px;padding:12px 70px;border-top:2px solid #e0c96a}
@media print{@page{size:1280px 720px;margin:0}html,body{background:none;height:auto}
 .slide{display:flex!important;position:relative;transform:none!important;page-break-after:always;break-after:page}.hint,.notes{display:none!important}}
"""

JS = """
const slides=[...document.querySelectorAll(".slide")];let i=Math.max(0,Math.min(slides.length-1,(parseInt(location.hash.slice(1))||1)-1))
function fit(){const k=Math.min(innerWidth/1280,innerHeight/720);slides.forEach(s=>s.style.transform=`scale(${k})`)}
function show(n){i=Math.max(0,Math.min(slides.length-1,n));slides.forEach((s,j)=>s.classList.toggle("on",j===i));history.replaceState(null,"","#"+(i+1))}
addEventListener("keydown",e=>{if(["ArrowRight","PageDown"," ","Enter"].includes(e.key)){e.preventDefault();show(i+1)}
 else if(["ArrowLeft","PageUp","Backspace"].includes(e.key))show(i-1);else if(e.key==="Home")show(0);else if(e.key==="End")show(slides.length-1)
 else if(e.key==="n"||e.key==="N")document.body.classList.toggle("shownotes");else if(e.key==="f"||e.key==="F")document.documentElement.requestFullscreen?.()})
addEventListener("click",e=>show(e.clientX>innerWidth/3?i+1:i-1))
let x0=null;addEventListener("touchstart",e=>x0=e.touches[0].clientX);addEventListener("touchend",e=>{if(x0===null)return;const d=e.changedTouches[0].clientX-x0;if(Math.abs(d)>40)show(d<0?i+1:i-1);x0=null})
addEventListener("resize",fit);fit();show(i)
"""


def build():
    n = len(SLIDES)
    parts = []
    for k, (kind, title, body, notes) in enumerate(SLIDES, 1):
        bar = f'<div class="bar"><span>{k - 1:02d}</span>{title}</div>' if title else ""
        parts.append(f'<section class="slide {kind}">{bar}<div class="body">{body}</div><aside class="notes">{escape(notes)}</aside>'
                     f'<div class="num">{k} / {n}</div></section>')
    html = (f'<!doctype html>\n<html lang="en">\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1">\n'
            f'<title>One app, any AI agent · Agent Client Protocol · TechTalk</title>\n<style>{CSS}</style>\n'
            + "\n".join(parts) + f"\n<script>{JS}</script>\n</html>\n")
    OUT.write_text(html, encoding="utf-8")
    print(f"wrote {OUT} ({n} slides)")


if __name__ == "__main__":
    build()
