# Protocol notes: Puya-based "ARM USB Gaming Mouse" (36b7:fd13)

> Based on the Redragon protocol work of **[dokutan/mouse_m908](https://github.com/dokutan/mouse_m908)**.
> Their M908 documentation covers almost all of this. These notes record what was confirmed on this
> clone and what differs.

Everything here was confirmed on the device unless marked otherwise.

## Identification

| | |
|---|---|
| USB ID | `36b7:fd13` (vendor 0x36B7 = Puya Semiconductor, the default VID in Puya's SDK examples) |
| Product string | `ARM USB Gaming Mouse`, manufacturer `ARM`, bcdDevice 1.26 |
| MCU | Puya PY32 series (most likely PY32F071/F072, the USB-capable parts) |
| Sold as | E-YOOSO X-39 Pro (Temu listing). Genuine E-YOOSO X-39 software targets Holtek `04d9:*` and does not work. |
| Interfaces | 0 mouse (67-byte report descriptor), 1 keyboard (47), 2 vendor/consumer (106) |

The descriptor sizes, memory layout and button codes match the **Redragon M908 Impact** (Holtek `04d9:fc4d`).
This firmware is a clone of that protocol, documented by [dokutan/mouse_m908](https://github.com/dokutan/mouse_m908).

## Transport

Interface 2, usage page `0xFFA0`. Feature reports 2 (15 B), 3 (63 B), 4 (255 B), 5 (1023 B), 6 (2047 B).
Input reports 7 and 8 (7 B). All commands are `SET_FEATURE` on report 2; replies come back via `GET_FEATURE` report 2.

| Command | Bytes (after report id 02) | Notes |
|---|---|---|
| Start session | `f5 00` | Required before every batch of commands |
| Read | `f2 <addr lo> <addr hi> <len>` | Reply: `08 <addr lo> <addr hi> <len> 00 fa fa <data…>`. Use len ≤ 8; 32-byte reads via report 3 sometimes returned stale data. |
| Write | `f3 <addr lo> <addr hi> <len> 00 00 00 <data…>` | len ≤ 8. Several writes may share one session. After a write, reads are ignored until the next `f5 00`. |
| Finish | `f5 01` | Commits the writes. Without it, writes are discarded. |
| Apply | `f1 02 <mask>` | Sent by the official M908 software after profile changes. Not required for DPI/lighting/buttons here. |

`SET_FEATURE` on report 5 is rejected (EPIPE). `GET_FEATURE` 5/6 returns the I/O buffer (the last reply, then a settings mirror).
Changes take effect immediately, with no replug needed.

## Memory map

| Address | Meaning |
|---|---|
| `0x20 + 2p` | Scroll speed per profile (M908 layout, unverified) |
| `0x2c` | Active profile, 0-based |
| `0x32 + 2p` | Polling rate per profile: `1`=1000 Hz, `2`=500, `4`=250, `8`=125 (M908 values; dropdown not yet verified) |
| profile base | `0x40`, `0x100`, `0x1b0`, `0x260`, `0x310` for profiles 1–5 |
| base + `0x00` | Number of DPI stages (5) |
| base + `0x02` | Current DPI stage, 0-based |
| base + `0x04 + 6i` | DPI stage *i*: `enabled, X lo, X hi, Y lo, Y hi, 00`. Defaults are levels 5/10/20/30/40; the DPI per level is not calibrated. |
| base + `0x42 + 4s` | Button slot *s* (24 slots, 4 bytes each) |
| `0x448 + 8p` | Lighting per profile: `80, R, G, B, mode, speed, mode2, brightness` |
| `0x478 + 0xc8·n` | Macro *n* (0–14), 200 bytes each, shared by all profiles. Slot 0 verified, 1–14 follow the M908 layout. |
| `0x1030–0x1417` | Readable, erased (`ff`). Reads at `0x1418` and above return a stale reply. |

### Button slots
0 left, 1 right, 2 middle, 3 fire, 4 DPI+, 5 DPI−, 6–17 side buttons 1–12, 18 top button, 19–21 unused, 22 scroll up, 23 scroll down.

### Button codes (4 bytes)
`81` left, `82` right, `83` middle, `84` back, `85` forward, `88` DPI cycle, `89` DPI−, `8a` DPI+, `8b`/`8c` scroll up/down,
`8d` profile switch, `94`/`95` profile ±, `99 81 03 0a` fire (3× left), `9b 04` LED mode switch, `9b 01` DPI LED toggle,
`8e 01 <usage>` media key, `90 00 <HID usage> 00` keyboard key, `91 <macro n> <times> 00` play macro, `00` disabled.

`90` sends exactly one key. **There is no modifier mask:** unlike the M908 notes, this firmware ignores bytes 1
and 3 (tested `90 02 06 00`, `90 00 06 02`, `90 e1 06 00`, `90 20 06 00`, `90 00 06 e1`: all send plain `c`).
A modifier usage in byte 2 sends that modifier alone (tested `90 02 e1 06`: sends only `e1`, left Shift). Key combos need a macro.

`91 n 01 00` plays macro *n* once (verified). From the M908 decoder, unverified here: `91 n k 00` plays it *k*
times, `91 40+n 01 00` repeats until pressed again, `91 80+n 01 00` repeats while held.
A button bound to an erased (`ff`) macro sends nothing.

### Macros
Macro data is a list of 3-byte events, zero-padded to 200 bytes (at most 66 events):

| Event | Meaning |
|---|---|
| `84 <usage> 00` | Key down (modifiers are usages `e0`–`e7`) |
| `04 <usage> 00` | Key up |
| `06 <t> 00` | Delay *t* × 10 ms (verified: `06 0a 00` holds 100 ms) |
| `81 <mask> 00` / `01 <mask> 00` | Mouse button down / up, mask 1 left, 2 right, 4 middle, 8 back, 16 forward (M908, unverified) |
| `00` | End (padding) |

Erased slots read as `ff`, so always pad with `00`. Shift+c (verified on the keyboard interface):
`84 e1 00  84 06 00  06 0a 00  04 06 00  04 e1 00`, which the mouse sends as reports
`02 00 00…`, `02 00 06…`, `02 00 00…`, `00 00 00…`.

### Lighting (this firmware's own values, NOT the M908 table)
- `mode` / `mode2`: `00/03` off, `01/01` solid colour, `02/01` breathing, `03/01` rainbow, `04/01` blinking
- `speed`: 1 = fastest … 8 = slowest (firmware default 5)
- `brightness`: 0 off, 1–3 dim → bright; values above 3 look the same as 3 (firmware default 3)

## Events (input report 8, unsolicited)
- `01 <profile>`: profile changed (bottom "mod switch" button)
- `02 <stage>`: DPI stage changed
- `09 00 <mode> <speed> <mode2> <brightness>`: lighting changed via the LED-mode-switch function
