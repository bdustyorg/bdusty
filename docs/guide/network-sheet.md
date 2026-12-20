# Network sheet

A blank template for recording your own hardware and settings. Copy it to a private
place (a notes app, a file in your home folder, a printed page in a drawer), **not**
into a git repository. It will hold serial numbers, places and names that identify
you.

Never write keys or passwords here. Put the `bdusty` channel's key and the repeaters'
admin passwords in your password manager. bdusty keeps the hub secret in
`~/.config/bdusty/secrets.env`.

To make a copy to fill in:

```sh
bdusty guide network-sheet --raw > ~/my-network-sheet.md
```

## Network

| | |
|---|---|
| Network name (public) | |
| Hub host | |
| Bridge name(s) | |
| Bridged channel | `bdusty` |
| Other channels published read-only | |
| Radio preset | `us` (910.525 MHz, 62.5 kHz, SF7, CR 4/5) |
| MeshCore firmware version | |
| bdusty version (`bdusty --version`) | |
| Date set up | |

## Base station

| | |
|---|---|
| Computer (model, OS) | |
| Where it is | |
| Base radio board and role | `companion-usb` |
| Base radio name | |
| Port (`/dev/serial/by-id/...`) | |
| Station service installed (date) | |
| Lingering enabled (`loginctl enable-linger`) | yes / no |

## Radios

One row per radio. "Where" can be vague ("upstairs window", "barn roof").

| Name | Board | Role | Firmware | Where | Power | Admin password changed | Notes |
|---|---|---|---|---|---|---|---|
| | | | | | | | |
| | | | | | | | |
| | | | | | | | |
| | | | | | | | |

## Sensors

| Node name | What it measures | `every_minutes` | Secret's name in `secrets.env` |
|---|---|---|---|
| | | | |

## Log

Changes, outages, firmware updates, things you learned.

| Date | What happened |
|---|---|
| | |
| | |
