# narsil-demo-pack

A small [narsil](https://github.com/AlexsJones/narsil) pack to try, read and copy. It adds a made-up
inventory to narsil (sites, their racks, the machines in them): tools the agent can call, two slash
commands that draw what those tools return, and a page of context every session reads.

Nothing in it is real, and it only reads the JSON file it ships with. It needs narsil 0.22 or later
and `python3`.

<p align="center"><img src="img/pack-view.png" alt="The demo pack's /sites window in narsil: five sites in a table, each with its city, stage, racks, machines and a mark for how its machines stand" width="880"></p>

## Try it

```sh
narsil pack add https://github.com/AlexsJones/narsil-demo-pack
```

narsil clones the pack, shows what it will run on your machine, and keeps nothing until you say
yes. The same can be done inside narsil: `/packs`, then `a`, then the address.

<p align="center"><img src="img/pack-trust.png" alt="The /packs window asking whether to trust the demo pack: its MCP server, its two commands and its context file are listed above the question" width="880"></p>

Start narsil again, and then:

- `/sites` lists the sites. `/sites prod` lists one stage. Enter on a site opens its racks, enter on
  a rack opens its machines, and esc comes back up. `/` filters the rows and `r` asks again.
- `/site ald1` opens one site directly.
- The super bar has a **Demo** section with both commands.
- The agent has the tools too. Ask it "which demo sites have machines that are not ready?" and it
  calls `mcp__demo-inv__list_sites`, already knowing what a site and a stage are from the context.

<p align="center"><img src="img/pack-open.png" alt="A rack of the demo site ald1, opened from the sites window: its machines with their role, CPUs, GPUs and state, and the trail Sites, ald1, r02 in the title" width="880"></p>

`narsil pack remove demo` takes it away again.

## What is in it

```
pack.toml          the manifest: the server, the commands, the context
server.py          the MCP server (standard library only, so there is nothing to build)
data/sites.json    the made-up inventory the server reads
context/demo.md    what the agent is told about it in every session
```

**`pack.toml`** is all narsil reads. It names one MCP server, started from the pack's own directory
(`${PACK}`), two slash commands that each call one of its tools, and one context file:

```toml
name = "demo"
description = "A made-up inventory: sites, their racks, and the machines in them"
requires = "0.22"

[mcp.servers.inv]                 # known to narsil as demo-inv
command = "python3"
args = ["${PACK}/server.py"]

[[commands]]
name = "/sites"
args = "[stage]"
does = "the demo sites, in one stage (stg, prod) or all"
tool = "list_sites"
input = { stage = "$1" }          # the first word typed after /sites; left out if none was

[context]
files = ["context/demo.md"]
```

**`server.py`** answers each tool call twice over. The text in `content` is what the agent reads.
The `structuredContent`, marked `"narsil.view": 1`, is what narsil draws when you run the command:

```json
{
  "narsil.view": 1,
  "title": "Sites",
  "columns": ["Site", "City", "Stage", "Racks", "Machines", "State"],
  "rows": [
    {"cells": ["ald1", "Alderby", "prod", 4, 17, "2 not ready"], "status": "warn",
     "open": {"tool": "get_site", "input": {"id": "ald1"}}}
  ]
}
```

`status` puts a mark on the row (`ok` ●, `warn` !, `bad` ✕, `off` ○, `busy` …). `open` makes enter
call another tool of the same server and show its answer a page deeper. Every tool here is marked
`readOnlyHint`, which is what lets a row open it, and lets the agent call it without asking.

## Make your own

1. **Copy this repository** and rename it. In `pack.toml`, set `name` to your own (1 to 16
   lowercase letters, digits or `-`). Your server becomes `<name>-<server>` and its tools
   `mcp__<name>-<server>__*`.
2. **Write the tools.** Replace `list_sites` and the rest in `server.py` with calls to whatever your
   organisation has: an inventory API, a CLI, a database. The server runs as you, so it can use the
   login already on your machine. When that login is missing, say how to sign in: the window shows
   the message as it is. Any language works. If yours needs compiling or installing, add a
   `[build]` command to `pack.toml`, which runs in the pack's directory once the pack is trusted.
3. **Return a view** from the tools behind slash commands, with text beside it for the agent. Mark
   the tools that only read with `readOnlyHint`.
4. **Add the commands** to `pack.toml`: a name, the tool it calls, and how what is typed fills the
   tool's input (`$1`, `$2`, … are the words typed, `$*` all of it).
5. **Write the context**: what your organisation's words mean, which things are easily confused,
   and which tool answers which question. It is carried on every call, so keep it short.
6. **Try it from your checkout**, with no need to push first:

   ```sh
   git commit -am "my pack"            # narsil pins a pack to a commit, so commit before adding
   narsil pack add ~/code/my-pack
   narsil pack update my-pack          # after each further commit
   ```

7. **Push it to a private repository** on your own git host. Colleagues add it with
   `narsil pack add your-org/your-pack` (GitHub, over SSH) or any git address. Whoever cannot read
   the repository cannot add the pack, and nothing of it is in narsil itself. They move to a new
   version with `narsil pack update`, which shows what changed and asks again.

The whole of it is in narsil's [packs documentation](https://github.com/AlexsJones/narsil/blob/main/docs/packs.md):
the manifest, the view, and what is and is not trusted.
