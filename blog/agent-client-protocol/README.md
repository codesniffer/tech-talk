# Agent Client Protocol · blog copies

Everything here comes from the five articles in [llms/agent-client-protocol](../../llms/agent-client-protocol/). GitHub stays the source of truth.

| Folder | What's in it | How to use it |
| --- | --- | --- |
| [medium/](medium/) | One `.md` and one `.html` per part, plus `00-acp-explained` for the complete guide | Open the `.html` in a browser, copy, paste into Medium. The `.md` is for reviewing on GitHub. |
| [linkedin/](linkedin/) | One post for the whole series, and its image `acp-at-a-glance.png` | Copy the text below the line, attach the image, add the Medium link. |
| [slides/](slides/) | One 15-slide talk on ACP covering all five parts, and a PDF of it | Present from the browser, or upload the PDF to LinkedIn as a document. |
| [publish.md](publish.md) | The checklist and the live URLs | Fill in each URL after you publish. |

## Rebuild the Medium copies

After you change any article, run this from the repository root:

```sh
python3 blog/agent-client-protocol/build.py
```

It needs only Python 3. It rewrites every file in `medium/` and changes the articles in four ways:

- Images and links point to full GitHub URLs, so they work on Medium.
- Tables become bulleted lists, because Medium has no tables.
- "Under the hood" boxes become small headings, because Medium can't collapse sections.
- A line under the title and a footer link back to the series on GitHub.

The images load from the `main` branch, so merge an article change before you paste it into Medium.

## Use the slides

[slides/index.html](slides/index.html) is a 15-slide talk of about 20 minutes. It covers all five parts at a high level: what ACP is, how an app and an agent connect, the main messages, what carries over when you switch agents, scenarios, the lab, other screens and the design. It leaves out the code.

Open it in any browser. It's one file with no images to load, so it also works when downloaded on its own.

| Key | Action |
| --- | --- |
| → or Space | Next slide |
| ← | Previous slide |
| F | Full screen |
| N | Show or hide speaker notes |

To change a slide, edit the `SLIDES` list in [slides/build_slides.py](slides/build_slides.py), then run:

```sh
python3 blog/agent-client-protocol/slides/build_slides.py
```

To make a new PDF, open the deck in Chrome or Edge, print, choose **Save as PDF**, set margins to **None** and turn on **Background graphics**.

Ways to use the deck:

- **A tech talk or meetup.** Slide 13's notes suggest a live demo: start a turn on the laptop, close the tab and pick it up on the phone.
- **A LinkedIn carousel.** Later, upload [agent-client-protocol.pdf](slides/agent-client-protocol.pdf) as a document post. Readers swipe through the 15 slides in the feed.
- **A team session**, followed by everyone running the lab with the simulator.
