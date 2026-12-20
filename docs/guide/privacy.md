# Privacy

What bdusty makes public, what the hub operator can see, and what never leaves your
mesh. Read this before you join a hub.

## Public: anyone can see it

- **Your network name.** The hub's status page lists every network, whether it is
  online, and how many messages it has passed. That is why the name should be a
  pseudonym, not your surname or your town.
- **Your radios' names, and whatever MeshCore broadcasts.** This is MeshCore, not
  bdusty: every radio regularly announces its name (an *advert*) to everyone in radio
  range, and a radio announces its position too if you set one. Don't name radios
  after people or addresses, and leave the position unset if you don't want it known.
- **Anything on the MeshCore `Public` channel.** Everyone in range with MeshCore can
  read it. bdusty doesn't bridge it unless you turn that on.

## Other meshes on your bridge

People on the other meshes see each bridged message as `[yournetwork] RadioName: text`.
They see your network name, the sending radio's name, and the text. Anyone in radio
range of their mesh who has their `bdusty` channel key sees it too.

## The hub operator

The hub passes plain text, so the person who runs the hub can read:

- every message on your bridged channel, with the sending radio's name and the time;
- what's on channels you publish read-only (`[[view]]`) and sensor readings you
  publish (`[[sensor]]`);
- your station's Internet address and when it is online;
- how many messages your station sent and received, and what it dropped.

The operator has a read-only password (`viewer`, used by `bdusty watch`) that shows all of
this for every network. It stays with the operator and is not given to members.

bdusty has no end-to-end encryption between meshes yet. Bridge only what you're happy
for the hub operator to read.

## What stays on your computer and your mesh

- **Direct messages.** Never bridged, never sent to the hub.
- **Channels you didn't list.** Only channels under `[[bridge]]` or `[[view]]` in
  `station.toml` ever leave your mesh.
- **Channel keys.** The `bdusty` channel's key stays on your radios (and wherever you
  wrote it down). bdusty doesn't store it, and the hub never sees it.
- **Radio identity keys and admin passwords.** They stay on the radios.
- **Your hub secret** (from the join token) is stored in
  `~/.config/bdusty/secrets.env`, readable only by you. It is sent only to the hub,
  as your station's password.
- **The station's database** in `~/.local/state/bdusty/` (what was heard and sent, for
  duplicate checks and limits) stays on the base station computer.
- **Your hardware list, ports, serial numbers and locations.** bdusty never sends them
  anywhere. Keep your notes on the [network sheet](network-sheet.md), outside any
  repository.

## Things to be careful with

- **`/dev/serial/by-id/` names contain serial numbers** (sometimes a MAC address).
  `bdusty doctor` and error messages can show them. Remove them before you share output.
- **The join token is a password.** Don't share it, and don't put it in a screenshot.
- **`secrets.env` holds your hub secret.** Never send it to anyone, and keep it out of
  backups that others can read.
- **Logs and screenshots** can contain radio names, network names, the path of your
  home folder (which includes your user name) and your computer's name. [First tester](first-tester.md) shows
  how to clean them up before sending.

## Leaving

`bdusty hub leave` deletes the hub settings and the secret from your computer;
after a restart the station runs local only. Ask the hub operator to delete your network on their side
too; that removes your login and your name from the status page.
