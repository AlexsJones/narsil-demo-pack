The demo pack is a made-up inventory, there to show what a narsil pack can do.

- A **site** is a data centre, named by a short code (`ald1`, `brk1`). Each is in one **stage**:
  `stg` (staging) or `prod` (production).
- A site holds **racks** (`r01`, `r02`), and a rack holds **machines**.
- A machine's **state** is `ready`, `provisioning`, `draining` or `failed`.

The tools: `list_sites` lists sites (give `stage` to narrow it), `get_site` lists one site's racks,
and `get_rack` lists one rack's machines. They only read. Nothing here is real.
