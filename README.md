# bdusty

bdusty links small LoRa radio meshes in different places over the Internet. Each place
runs [MeshCore](https://github.com/meshcore-dev/MeshCore) on cheap LoRa boards; one
radio on an always-on computer is the *base station*; a *hub* passes messages
between base stations. The `bdusty` command picks and flashes supported radios,
configures them, runs the base station and joins the hub. Only one private channel
is bridged, direct messages never are, relayed messages arrive tagged as
`[network] Name: text`, and your station strictly limits how much of your airtime the
Internet may use.

## Install

Linux (including Raspberry Pi OS 64-bit) or macOS; on Windows, use WSL:

```sh
curl -LsSf https://raw.githubusercontent.com/bdustyorg/bdusty/main/install.sh | sh
```

The installer adds [uv](https://docs.astral.sh/uv/) if you don't have it, then runs
`uv tool install` from this repository. It needs no `sudo`. Set `BDUSTY_REF=<tag>` to
install a release instead of `main`.

## Try it with no hardware

```sh
bdusty sim demo
```

Two simulated meshes, `alpha` and `bravo`, linked by a demo forwarder, all in one
process: watch a message cross from one mesh to the other and back. Then:

```sh
bdusty doctor      # is this computer ready for radios?
bdusty setup       # pick boards, flash, configure, set up the base station
bdusty guide       # the user guide, in the terminal
```

## The guide

The guide lives in [`docs/guide/`](docs/guide/index.md) and is built into the website
by `site/build.py`; `bdusty guide <page>` prints the same pages in a terminal.

- [What bdusty is](docs/guide/index.md) and [Quickstart](docs/guide/quickstart.md)
- [Hardware](docs/guide/hardware.md): what to buy, and [the boards](docs/guide/boards/index.md)
- [Base station](docs/guide/base-station.md) and [joining a hub](docs/guide/hub.md)
- [Repeaters](docs/guide/repeaters.md), [Advanced](docs/guide/advanced.md),
  [Troubleshooting](docs/guide/troubleshooting.md), [Privacy](docs/guide/privacy.md)
- [First tester checklist](docs/guide/first-tester.md) and a blank
  [network sheet](docs/guide/network-sheet.md)

## Commands

| Command | What it does |
|---|---|
| `bdusty setup` | wizard: the steps below, in order |
| `bdusty doctor` | checks serial permissions, ModemManager, uv, ports in use |
| `bdusty boards` | the board catalog (`catalog/boards.toml`) |
| `bdusty guide [page-or-board]` | the guide in the terminal |
| `bdusty radio flash / config / info` | flash pinned MeshCore firmware; set name, radio preset, channel |
| `bdusty station init / run / status / install-service` | the base station |
| `bdusty hub join - / leave / status` | the station's side of a hub (`join -` reads the token from stdin) |
| `bdusty watch` | for hub operators: read-only view of every network on the hub |
| `bdusty sim demo` | two simulated meshes, no hardware |
| `bdusty add cam` | install the optional `bdusty cam` plugin from `bdusty-cam` |

## The bdusty family

| Repository | What |
|---|---|
| [bdusty](https://github.com/bdustyorg/bdusty) (this one) | the `bdusty` CLI, board catalog and firmware lock, base station, hub client, wire contracts, simulator, guide and website, installer |
| [bdusty-cam](https://github.com/bdustyorg/bdusty-cam) | wildlife and trail cameras: firmware, phone app, camera contracts, the `bdusty cam` plugin, an experimental camera hub |
| [bdusty-hardware](https://github.com/bdustyorg/bdusty-hardware) | CAD and PCB sources for the cameras, including a LoRa hat |
| [bdusty-skywatch](https://github.com/bdustyorg/bdusty-skywatch) | experimental: acoustic aircraft-locating sensor nodes on a custom LoRa link (not MeshCore) |

The hub service is run by the bdusty project; its server code is not public. To join,
ask the hub operator for a join token (see [the hub page](docs/guide/hub.md)).
Everything a station needs, including the wire contracts in [`contracts/`](contracts/),
is in this repository.

## Develop and test

```sh
uv sync                                   # once: creates .venv
.venv/bin/python -m pytest -q             # all tests
make test-unit                            # no containers, no hardware
make test-integration                     # needs podman and the eclipse-mosquitto:2 image
make site-build site-check                # build the website into site/dist/ and check its links
make site-serve                           # preview it on http://127.0.0.1:18082/
make privacy                              # must pass before any commit or push
```

Integration tests skip when podman or the broker image is missing; the installer test
also needs the `debian:bookworm-slim` image and network access. Hardware tests run
only with `BDUSTY_HIL_PORT` set. Tests never open a serial port on their own.
Contributors: the frozen interfaces are in
[`docs/design/interfaces.md`](docs/design/interfaces.md), and notes for coding agents
in [`AGENTS.md`](AGENTS.md).

## Privacy rule

Nothing identifying goes into this repository: no real node or person names, keys,
MAC addresses, USB serial numbers, host names, network addresses, home locations or
machine paths. Examples use `alpha`/`bravo`, `BaseStation`, `Repeater1`,
`/dev/serial/by-id/usb-EXAMPLE-if00` and `hub.example.org`. `make privacy` scans the
tree (and `make hooks` adds a pre-push check); keep your own hardware notes on a
[network sheet](docs/guide/network-sheet.md) outside any repository.

## License

MIT; see [LICENSE](LICENSE).
