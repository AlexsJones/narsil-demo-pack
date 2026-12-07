#!/usr/bin/env python3
"""The demo pack's MCP server: a made-up inventory, read from data/sites.json.

It speaks MCP over stdio (one JSON-RPC message a line) with nothing but the
standard library, so the pack needs no build. Each tool answers twice:

- `content`, text, which is what the agent reads when it calls the tool;
- `structuredContent` carrying `"narsil.view": 1`, which narsil draws as a
  table when the tool is called from one of the pack's slash commands.

A row's `open` names another tool of this server: enter on the row calls it
and shows the answer a page deeper.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "data", "sites.json")) as f:
    SITES = json.load(f)["sites"]

# How a machine's state is marked in a view: ok ●, busy …, warn !, bad ✕.
MARK = {"ready": "ok", "provisioning": "busy", "draining": "warn", "failed": "bad"}


def worst(machines):
    """The mark for a rack or a site: that of the machine worst off."""
    for mark in ("bad", "warn", "busy"):
        if any(MARK[m["state"]] == mark for m in machines):
            return mark
    return "ok"


def machines_of(site):
    return [m for rack in site["racks"] for m in rack["machines"]]


def not_ready(machines):
    n = sum(1 for m in machines if m["state"] != "ready")
    return "all ready" if n == 0 else f"{n} not ready"


def list_sites(args):
    stage = (args.get("stage") or "").strip()
    if stage and stage not in ("stg", "prod"):
        raise ValueError(f"there is no stage `{stage}`: stg or prod")
    sites = [s for s in SITES if not stage or s["stage"] == stage]
    rows = []
    for s in sites:
        ms = machines_of(s)
        rows.append({
            "cells": [s["id"], s["city"], s["stage"], len(s["racks"]), len(ms), not_ready(ms)],
            "status": worst(ms),
            "open": {"tool": "get_site", "input": {"id": s["id"]}},
        })
    view = {
        "narsil.view": 1,
        "title": f"Sites · {stage}" if stage else "Sites",
        "subtitle": "the demo pack's made-up inventory",
        "columns": ["Site", "City", "Stage", "Racks", "Machines", "State"],
        "rows": rows,
        "notes": ["enter opens a site's racks"],
    }
    text = "\n".join(f"{s['id']} ({s['city']}, {s['stage']}): {len(s['racks'])} racks, {len(machines_of(s))} machines, {not_ready(machines_of(s))}" for s in sites)
    return text or "no sites", view


def find_site(site_id):
    site_id = (site_id or "").strip()
    if not site_id:
        raise ValueError("which site? give its id, as `/sites` lists them: /site ald1")
    for s in SITES:
        if s["id"] == site_id:
            return s
    raise ValueError(f"there is no site `{site_id}`: {', '.join(s['id'] for s in SITES)}")


def get_site(args):
    s = find_site(args.get("id"))
    rows = [{
        "cells": [r["id"], len(r["machines"]), f"{r['power_kw']} kW", not_ready(r["machines"])],
        "status": worst(r["machines"]),
        "open": {"tool": "get_rack", "input": {"site": s["id"], "rack": r["id"]}},
    } for r in s["racks"]]
    view = {
        "narsil.view": 1,
        "title": s["id"],
        "subtitle": f"{s['city']} · {s['stage']}",
        "columns": ["Rack", "Machines", "Power", "State"],
        "rows": rows,
    }
    text = "\n".join(f"{s['id']} {r['id']}: {len(r['machines'])} machines, {r['power_kw']} kW, {not_ready(r['machines'])}" for r in s["racks"])
    return text, view


def get_rack(args):
    s = find_site(args.get("site"))
    rack = next((r for r in s["racks"] if r["id"] == args.get("rack")), None)
    if rack is None:
        raise ValueError(f"{s['id']} has no rack `{args.get('rack')}`: {', '.join(r['id'] for r in s['racks'])}")
    rows = [{"cells": [m["name"], m["role"], m["cpus"], m["gpus"], m["state"]], "status": MARK[m["state"]]} for m in rack["machines"]]
    view = {
        "narsil.view": 1,
        "title": rack["id"],
        "subtitle": f"{s['id']} · {rack['power_kw']} kW",
        "columns": ["Machine", "Role", "CPUs", "GPUs", "State"],
        "rows": rows,
    }
    text = "\n".join(f"{m['name']}: {m['role']}, {m['cpus']} CPUs, GPUs {m['gpus']}, {m['state']}" for m in rack["machines"])
    return text, view


def tool(name, description, properties, required=()):
    return {
        "name": name,
        "description": description,
        "inputSchema": {"type": "object", "properties": properties, "required": list(required)},
        # Read-only: the agent may call it without asking in `ask` mode, and
        # a row of a view may open it.
        "annotations": {"readOnlyHint": True},
    }


TOOLS = {
    "list_sites": (list_sites, tool("list_sites", "The demo inventory's sites: where each is, its stage, and how its machines stand.",
                                    {"stage": {"type": "string", "enum": ["stg", "prod"], "description": "Only the sites in this stage."}})),
    "get_site": (get_site, tool("get_site", "One demo site's racks: machines, power, and how they stand.",
                                {"id": {"type": "string", "description": "The site's id, e.g. ald1."}}, ["id"])),
    "get_rack": (get_rack, tool("get_rack", "The machines in one rack of a demo site: role, CPUs, GPUs and state.",
                                {"site": {"type": "string"}, "rack": {"type": "string", "description": "The rack's id, e.g. r01."}}, ["site", "rack"])),
}


def call(params):
    name = params.get("name")
    if name not in TOOLS:
        raise KeyError(name)
    try:
        text, view = TOOLS[name][0](params.get("arguments") or {})
    except ValueError as e:
        # A mistake in what was asked: said plainly, for the window and the agent alike.
        return {"content": [{"type": "text", "text": str(e)}], "isError": True}
    return {"content": [{"type": "text", "text": text}], "structuredContent": view}


def answer(msg):
    method, params = msg.get("method"), msg.get("params") or {}
    if method == "initialize":
        return {
            "protocolVersion": params.get("protocolVersion", "2025-06-18"),
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "narsil-demo-pack", "version": "1.0.0"},
            "instructions": "A made-up inventory for trying narsil packs. Nothing here is real.",
        }
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": [spec for _, spec in TOOLS.values()]}
    if method == "tools/call":
        return call(params)
    raise KeyError(method)


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        if "id" not in msg:
            continue  # a notification: nothing to answer
        try:
            reply = {"jsonrpc": "2.0", "id": msg["id"], "result": answer(msg)}
        except KeyError as e:
            reply = {"jsonrpc": "2.0", "id": msg["id"], "error": {"code": -32601, "message": f"not found: {e.args[0]}"}}
        sys.stdout.write(json.dumps(reply) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
