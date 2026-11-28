# URL options for testing

Append options after `?`, separating them with `&`. Example:

```text
http://localhost:8791/?items=boots,wand,lantern&colas=5&skipIntro=1
```

This gives Boots, Wand and Lantern, five fireball slots, full weapon energy,
and starts directly in the Forest. Up jumps, Space fires; Caps Lock uses the Wand while grounded.

| Parameter | Accepted values | Effect |
|---|---|---|
| `items` | Comma-separated item names | Adds the listed inventory items |
| `colas` | Integer 0–5 | Sets simultaneous fireball capacity; positive values also start with full weapon energy |
| `weapon` | Integer 0–12 | Sets starting weapon energy, overriding the Cola default |
| `shield` | Integer 0–6 | Sets starting shield; cancels the initial recharge so the override is not immediately replaced |
| `skipIntro` | `1` or `true` | Skips notice, title, story, legend and arrival animation |
| `door` | Door ID such as `lake-3` | Starts at that door, as if arriving through it (see [Door IDs](#door-ids)) |

Supported `items` names:

- Tools: `key`, `boots`, `wand`, `lantern`, `corkscrew`.
- Treasures: `gems`, `crown`, `gold`.
- `all` is shorthand for **all five tools**, not treasures or consumables.
- `cola` is shorthand for `colas=1`; `shield` grants full shield. Explicit numeric
  parameters override these shorthands. Use `colas=5` for maximum fireball capacity.

Item names ignore case and surrounding whitespace. Repeating `items` combines
the lists, without duplicates. Unknown items/parameters and malformed numeric
values are ignored. Valid safe integers outside the ranges are clamped to the
original caps; omitted values retain normal gameplay defaults.

## Examples

All tools, ready to fire, full shield, no intro:

```text
http://localhost:8791/?items=all&colas=5&shield=6&skipIntro=1
```

Only the Door Key, with normal startup:

```text
http://localhost:8791/?items=key
```

Test recharging an empty weapon with two fireball slots:

```text
http://localhost:8791/?colas=2&weapon=0&skipIntro=1
```

## Door IDs

Every door has an ID `AREA-n`: the area name plus its number within that level, counted from 1
in strip order and then door slot. Use it as `?door=lake-3` (case-insensitive; `LAKE3`,
`lake_3` also work; unknown IDs are ignored). Example, Lake's rocket door with all tools:

```text
http://localhost:8791/?door=lake-4&items=all&skipIntro=1
```

The player starts standing at that door (in Remastered, at the measured painted door once the
scene is loaded) facing the middle of the strip. The backquote dev overlay shows the nearest
door ID as `door:`. Implementation: `web/src/door_ids.js` (`doorCatalog`, `findDoor`).

| ID | Strip | Slot | Leads to (area-strip) |
|---|---|---|---|
| `LAKE-1` | 0 | 0 | FOREST-2 |
| `LAKE-2` | 0 | 1 | SHED-0 |
| `LAKE-3` | 2 | 0 | CAVE-0 |
| `LAKE-4` | 2 | 1 | SPACE-0 |
| `LAKE-5` | 2 | 2 | BASE-1 |
| `FOREST-1` | 0 | 0 | CASTLE-0 |
| `FOREST-2` | 2 | 0 | LAKE-0 |
| `FOREST-3` | 2 | 1 | COMP-2 |
| `SPACE-1` | 0 | 0 | LAKE-2 |
| `SPACE-2` | 2 | 0 | BASE-0 |
| `BASE-1` | 0 | 0 | BASE-2 |
| `BASE-2` | 0 | 1 | BASE-1 |
| `BASE-3` | 0 | 2 | SPACE-2 |
| `BASE-4` | 1 | 0 | LAKE-2 |
| `BASE-5` | 1 | 1 | BASE-0 |
| `BASE-6` | 1 | 2 | BASE-2 |
| `BASE-7` | 2 | 0 | BASE-0 |
| `BASE-8` | 2 | 1 | BASE-1 |
| `CAVE-1` | 0 | 0 | LAKE-2 |
| `CAVE-2` | 0 | 1 | CAVE-1 |
| `CAVE-3` | 0 | 2 | CAVE-2 |
| `CAVE-4` | 1 | 0 | CAVE-0 |
| `CAVE-5` | 2 | 0 | CAVE-0 |
| `SHED-1` | 0 | 0 | LAKE-0 |
| `SHED-2` | 1 | 0 | SHED-2 |
| `SHED-3` | 2 | 0 | SHED-1 |
| `SHED-4` | 2 | 1 | COMP-0 |
| `CASTLE-1` | 0 | 0 | FOREST-0 |
| `CASTLE-2` | 0 | 1 | CASTLE-2 |
| `CASTLE-3` | 0 | 2 | CASTLE-1 |
| `CASTLE-4` | 1 | 0 | CASTLE-0 |
| `CASTLE-5` | 1 | 1 | CASTLE-2 |
| `CASTLE-6` | 2 | 0 | CASTLE-1 |
| `CASTLE-7` | 2 | 1 | CASTLE-0 |
| `COMP-1` | 0 | 0 | SHED-2 |
| `COMP-2` | 2 | 0 | FOREST-2 |

## Lifetime and limitations

- Options are applied at initial run creation and again on **New game**. Remove
  the query string and reload to return to normal starting inventory/settings.
- These are initial values, not invincibility or frozen counters: energy can
  recharge and shield can be damaged during play.
- Granted items do not award points/extra lives or mark map pickups collected.
  Original pickups remain available. Granting all three treasures now arms the
  victory countdown as a practice preview, without granting pickup points/lives.
  Try `?items=gems,crown,gold&skipIntro=1`; see [Victory sequence](victory.md).
- Any inventory/energy/shield grants classify the run for the separate **practice**
  high-score table. `skipIntro=1` alone still uses the normal table. Debug strip/area
  selection also marks the current run as practice.
- `door` is the only option that changes the start position (area, strip, position, facing
  towards the strip centre). It does not change door rules; the Door Key is still needed to
  use a door (add `items=key`). A door start marks the run as practice, like debug strip changes.
- Skipping the intro does not bypass browser audio rules: sound still needs a
  keyboard/click gesture to activate.
- Inspect the normalized setup through `window.__testOptions` in the console.
  Implementation: `web/src/test_options.js`; no query string is executed as code.
