# owner: T5
"""Flashing and configuring MeshCore radios over USB serial.

Modules:
- ``ports``: find serial ports and decide whether bdusty may touch one. Nothing here
  opens a device: it reads ``/dev/serial/by-id`` links, sysfs and ``/proc``.
- ``firmware``: download a locked firmware file into the cache and verify it.
- ``flash``: build the esptool / adafruit-nrfutil commands, and run them on request.
- ``presets``: radio presets (``us``).
- ``companion``: configure or read a companion radio through the ``meshcore`` library.
- ``console``: configure or read a repeater through its USB text console.
- ``doctor``: machine checks for ``bdusty doctor``.
- ``wizard``: the ``bdusty setup`` flow.

Every entry point that opens a port calls :func:`ports.check_port` first. It refuses
ports that are protected (``BDUSTY_PROTECTED_PORTS`` or ``protected_ports`` in
``~/.config/bdusty/radio.toml``) or that another process has open.
"""
