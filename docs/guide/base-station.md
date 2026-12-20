# Base station

The base station connects your mesh to the Internet. It is one radio, flashed as
`companion-usb`, plugged into a computer that stays on, running `bdusty station`.
It listens to your mesh's `bdusty` channel, sends what it hears to the hub, and
transmits messages from other meshes, within strict limits.

## What you need

- **An always-on computer.** A Raspberry Pi 3, 4, 5 or Zero 2 W with Raspberry Pi OS
  (64-bit) is plenty, and so is any spare Linux PC or a Mac that doesn't sleep.
  It needs a wired or Wi-Fi Internet connection, and a USB port that gives enough
  power (see [Hardware](hardware.md#what-to-check-when-you-buy)).
- **A base radio**, flashed with the `companion-usb` role. See the
  [board list](boards/index.md).
- **bdusty installed** on that computer (see [Quickstart](quickstart.md)).

`bdusty setup` does the steps on this page for you. This page explains them one at a
time, so you can do them by hand or understand what the wizard did.

## 1. Check the computer

```sh
bdusty doctor
```

Fix what it reports before going further. The usual ones on Linux:

- **Serial port permission.** Your user must be in the `dialout` group (`uucp` on
  Arch): `sudo usermod -aG dialout $USER`, then log out and back in.
- **ModemManager** grabs new USB serial ports for a few seconds to see whether they
  are modems, which upsets radios and flashing. See
  [Troubleshooting](troubleshooting.md#a-radio-disappears-or-flashing-fails-halfway).

## 2. Flash and configure the base radio

Plug the radio in (antenna attached), find its port with `ls -l /dev/serial/by-id/`,
then:

```sh
bdusty radio flash  --board heltec-v4 --role companion-usb --port /dev/serial/by-id/usb-EXAMPLE-if00
```

Use your board's id from `bdusty boards`. The board pages have the details and the
gotchas. On its own, `bdusty radio flash` checks the port, downloads the pinned
firmware, checks its checksum, and prints the exact commands it would run. Read them,
then run the same line again with `--yes` added to really flash. (`--dry-run` shows
the plan without downloading anything.)

Then give the radio a name, the radio settings and the private channel:

```sh
bdusty radio config --port /dev/serial/by-id/usb-EXAMPLE-if00 --name BaseStation --preset us --wait 60
```

The first start after a flash is slow (about 25 s on a Heltec V3); `--wait 60` keeps
trying until the radio answers. `--preset us` is MeshCore's recommended setting for the USA and Canada (910.525 MHz,
bandwidth 62.5 kHz, SF7, CR5). Every radio in your mesh needs the same setting.

## 3. Put the bdusty channel on your handhelds

bdusty bridges one channel, a private channel called `bdusty`. Every radio in your mesh
that should take part needs that channel with the **same secret key**, or it can't
read the messages.

- The first `bdusty radio config` creates the `bdusty` channel on that radio with a
  random secret key, and **prints the key once**: 32 hex characters and a
  `meshcore://channel/add?...` link. bdusty does not keep a copy. Write it on your
  [network sheet](network-sheet.md) or in your password manager straight away.
- To give another radio the same channel over USB, pass the key in. With `-`,
  bdusty reads it from the keyboard, so it doesn't end up in your shell history:

  ```sh
  bdusty radio config --port /dev/serial/by-id/usb-EXAMPLE-if00 --name Handheld1 --preset us --channel-secret -
  ```

- In the MeshCore phone app, add a private channel named `bdusty` and paste the key,
  or open the `meshcore://` link on the phone (for example from a QR code you make
  of it).
- Running `bdusty radio config` again on a radio that already has a `bdusty` channel
  keeps its key. `bdusty radio info` lists the channels on a radio.

Treat the channel key like a password: anyone with it can read and write the
channel. Each mesh has its own key; other meshes never see it, because the base
station sends only the decrypted text to the hub.

## 4. Write the station's settings

```sh
bdusty station init --network alpha --port /dev/serial/by-id/usb-EXAMPLE-if00
```

This writes `~/.config/bdusty/station.toml`. Leave out `--network` or `--port` and it
asks for them:

- **The network name** (`alpha` here): lowercase letters, digits, `-` or `_`, at most
  32 characters. **It is public.** Other meshes see it in front of every message from
  yours, and it appears on the hub's status page. Use a made-up name, not your
  surname or your town. `relay`, `viewer`, `recorder` and `hub` are reserved.
- **The serial port**: the base radio's `/dev/serial/by-id/` path. bdusty lists the
  ports it finds, by name only, and never picks one for you.

The bridged channel is `bdusty`. `--view CHANNEL` (repeatable) adds a channel to
publish read-only for viewers; sensor nodes and other settings are edited in the
file (see [Advanced](advanced.md)). Running `station init` again updates the file
rather than starting over (`--force` starts over).

An annotated example of the file is
[station.example.toml](../../examples/station.example.toml). Secrets never go in
this file; they live in `~/.config/bdusty/secrets.env` (readable only by you).

## 5. Try the station without the radio

The station can replay a script of pretend radio events instead of using the radio.
bdusty comes with one. Do step 4 first (the station needs its `station.toml`), then:

```sh
bdusty station run --fake demo
```

The fake radio has the `us` settings and hears four channel messages, one second
apart. Press Ctrl-C after that, then look at what the station made of them:

```sh
bdusty station status
```

Right after step 4 there is no bridge yet (`bdusty hub join` adds it), so the status
line `heard` ends in `4 (kept home 4, camera lines 0)`: nothing is sent anywhere. To
see the filtering, add a bridge and a read-only channel to
`~/.config/bdusty/station.toml` by hand:

```toml
[[bridge]]
name = "friends"
channel = "bdusty"

[[view]]
channel = "Family"
```

Run `bdusty station run --fake demo` again. Now the message on `bdusty` goes
up the bridge, the one on `Family` is published read-only, the one on `Public` stays
home, and the one that starts with `[bravo] ` (made to look as if it had come from
another mesh) is dropped. The status then shows:

```text
  heard     4 (kept home 1, camera lines 0)
  sent up   bridge 1, view 1, sensor 0
  dropped   up: marker 1
```

With no hub configured, "sent up" only means logged: the
station prints those lines with `local only (no hub)` in front, and nothing leaves
your computer. Delete the `[[view]]` lines again if you don't want that channel
published once you join a hub.

## 6. Run it with the radio

```sh
bdusty station run
```

Leave it running and send a message on the `bdusty` channel from a handheld. In a
second terminal:

```sh
bdusty station status
```

It shows whether the radio is connected, what the station has heard and sent, and
what it dropped and why. Nothing reaches other meshes until you
[join a hub](hub.md).

## 7. Keep it running

On Linux, run the station as a systemd **user** service, so it starts again after a
reboot or a crash and runs as you, not as root:

```sh
bdusty station install-service --output bdusty-station.service
```

This writes the service file into the current folder and prints the commands that
install and start it (copy it to `~/.config/systemd/user/`, then
`systemctl --user daemon-reload` and `systemctl --user enable --now bdusty-station.service`).
bdusty never installs the service itself. Without `--output` it prints the service
file instead. The station's log is then in
`journalctl --user -u bdusty-station.service -f`.

A user's services stop when that user logs out unless "lingering" is on. On a Pi or
a headless PC, turn it on once:

```sh
sudo loginctl enable-linger $USER
```

Only one program can use the base radio's USB port. Stop the station before you run
`bdusty radio info`, `bdusty radio config` or a flash on that radio, and start it again
afterwards.

## Checking that it works

- `bdusty station status`: the radio is up, and the heard and sent counts move.
- `bdusty hub status`: once you have joined a hub, whether the station is
  connected, the limits it applies, and anything it dropped.
- A message typed on a handheld in your mesh shows up on another mesh's radios as
  `[alpha] YourName: text`, and their replies appear on your handhelds as
  `BaseStation: [bravo] TheirName: text`.

If something is off, see [Troubleshooting](troubleshooting.md).
