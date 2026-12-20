# Joining a hub

A hub passes messages between base stations in different places. Each base station
keeps one connection open to the hub. When your station hears a message on your
bridged channel, it sends the text up; the hub passes it on to the other stations
on the same *bridge*, and each of them transmits it on its own mesh.

The hub is a private service run by the bdusty project. You don't install or run
one. You need a **join token** from the person who runs it (the *hub operator*).

## Get a join token

Send the hub operator:

- your **network name**, the public pseudonym you chose for `bdusty station init`
  (for example `alpha`);
- which **bridge** you want to join, if you know (for example `friends`, a group of
  meshes that talk to each other).

They send back one line that looks like this:

```text
bdusty1:hub.example.org:alpha:3q2-EXAMPLE-SECRET-dZk9
```

That is `bdusty1:<hub host>:<your network>:<secret>`. The secret is your station's
password on the hub. Treat the whole token like a password: don't paste it into a
chat with other people, a bug report or a screenshot.

## Join

On the base station computer:

```sh
bdusty hub join -
```

Paste the token when it asks (the input is hidden) and press Enter. Reading it this
way keeps the secret out of your shell history and out of the process list. Giving
the token on the command line, `bdusty hub join 'bdusty1:...'`, also works.

It asks which local channel to bridge (normally `bdusty`) and the bridge's name on the
hub, unless you pass `--channel` and `--bridge`. Then it:

- writes the hub host, the bridge and the network name from the token to
  `~/.config/bdusty/station.toml` (run `bdusty station init` first; join creates the
  file if it is missing, but then it has no radio port yet);
- stores the secret in `~/.config/bdusty/secrets.env`, readable only by you;
- prints the limits your station will enforce.

Restart the station (`bdusty station run`, or restart its service) so it connects.
Then check:

```sh
bdusty hub status
```

To leave: `bdusty hub leave` removes the hub settings and the secret; restart the
station and it runs local only. The hub operator can also remove your network at
any time.

## What is bridged, and what isn't

- **Only the channels you list are bridged.** By default that is one private channel
  named `bdusty`, with its own secret key on your mesh. The hub operator must also
  add your network to the bridge, so either side can stop it.
- **The MeshCore `Public` channel is not bridged** unless you set
  `allow_public = true` for it in `station.toml`. `Public` is shared by every MeshCore
  user in radio range, and many of them don't want Internet traffic on it. Bridge it
  only if the people around you agree.
- **Direct messages are never bridged.** They stay in your mesh.
- **Camera report lines are not bridged.** Text that matches the format bdusty
  cameras use on the mesh is published read-only and never relayed.
- **Messages that already came from the hub are never sent back up.** Every relayed
  message starts with a network tag, and the station never sends up text that starts
  with one. That is what stops loops.

## What other meshes see

A message from your mesh is transmitted on other meshes as:

```text
[alpha] Ann: we're at the trailhead
```

`alpha` is your network name and `Ann` is the name of the radio that sent it. MeshCore
adds the transmitting base radio's own name in front, so on a phone in the other mesh
it reads:

```text
BaseStation: [alpha] Ann: we're at the trailhead
```

A relayed message is cut to fit one radio packet (130 bytes in total, including the
tag), and a cut message ends with `..`. It is never split into two transmissions.

## Rate limits, and why they exist

LoRa radios share the same few frequencies with everyone nearby, and only one radio
can transmit at a time. Every message your base station sends is also repeated by
every repeater in your mesh. A busy channel on another mesh must not be able to fill
your airwaves, so your station limits what comes in from the Internet:

| Limit | Default |
|---|---|
| Transmissions from the Internet, per bridge | 12 per hour, at most 4 in a row, at least 5 seconds apart |
| Airtime used for them | 1 % of each hour, worked out from your radio's own settings |
| Waiting messages | at most 10; the oldest is dropped first |
| Age | a message older than 2 minutes is dropped, never sent late |

The hub also limits each network to 30 messages per hour going up (at most 10 in a
row). Over a limit, messages are dropped, counted, and shown in `bdusty hub status`.
They are not queued for later.

To change your station's limits, edit `[limits]` in `station.toml` (the
[example file](../../examples/station.example.toml) lists every one). You can lower
them freely. Before you raise them, think about the people who share your
frequencies. To receive from other meshes without ever transmitting, set
`transmit = false` under `[hub]` (or join with `--receive-only`).

## Two base stations in one mesh

v1 supports one base station per mesh. The hub forwards each message to every
other member of the bridge. If two stations share radio range, each drops a downlink
it has already heard on air and the hub sends both an `overlap` notice; an
occasional double transmission is accepted.

In practice: if a neighbour's station hears your mesh too, a message from another
mesh may now and then go out twice on your air. Each station waits a couple of
seconds before transmitting, so usually the second one hears the first and stays
quiet. If you see "overlap" notices in `bdusty hub status`, talk to the other
station's owner: one of you should leave the bridge.

## What the hub operator can see

The hub passes **plain text**. Your station decrypts the `bdusty` channel before
sending a message up, so the hub operator can read every bridged message, the
sender's radio name, your network name, and when it was sent. The hub also sees
your station's Internet address. It never sees your channel keys, your direct
messages, or channels you didn't bridge.

Bridge only what you're happy for the hub operator to read. See
[Privacy](privacy.md) for the full picture.

## For hub operators: watching every network

```sh
bdusty watch
```

`bdusty watch` shows every network's messages on the hub as they pass, read-only. It uses a
separate `viewer` login that can never transmit anything. Because that login sees
everyone's messages, keep its password to yourself and don't give it to members. Put it in
`~/.config/bdusty/secrets.env` as `BDUSTY_VIEWER_PASSWORD=...` (or set it in the
environment). Use `bdusty watch --network alpha` to see one network only.
