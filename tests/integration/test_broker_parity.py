"""ACL parity: the reference ACL (contracts/relay/acl) gives the same rights in real
mosquitto as in InMemoryBroker, so the simulator enforces what production enforces.

One table of (user, topic) writes and (user, topic, retained) reads is measured on
both; the sets must be equal. A few rights are also asserted outright.
"""

from __future__ import annotations

import time
import uuid

import pytest
from bdusty import contracts_dir
from bdusty.bus import InMemoryBroker, MqttBus

pytestmark = pytest.mark.integration

# The reference ACL plus an `observer` that may do anything, used to measure.
ACL = (contracts_dir() / "relay" / "acl").read_text() + "\nuser observer\ntopic readwrite #\n"
USERS = {"relay": "pw-r", "viewer": "pw-v", "alpha": "pw-a", "bravo": "pw-b", "observer": "pw-o",
         "recorder": "pw-rec"}
PEOPLE = ["alpha", "viewer", "recorder", "relay"]
TOPICS = [
    "bdusty/v1/up/alpha/bridge/friends", "bdusty/v1/up/alpha/chan/family", "bdusty/v1/up/bravo/bridge/friends",
    "bdusty/v1/up/viewer/bridge/x", "bdusty/v1/up/relay/bridge/x", "bdusty/v1/up/recorder/bridge/x",
    "bdusty/v1/up/alpha", "bdusty/v1/status/recorder",
    "bdusty/v1/status/alpha", "bdusty/v1/status/viewer", "bdusty/v1/status/alpha/x",
    "bdusty/v1/down/alpha/bridge/friends", "bdusty/v1/down/bravo/bridge/friends",
    "bdusty/v1/notice/alpha", "bdusty/v1/notice/bravo", "other/topic",
]
SENTINEL = "sentinel/done"


def measure(make_client, settle):
    """make_client(user) -> a connected Bus. Returns (writes, reads)."""
    sink = make_client("observer")
    seen: list = []
    sink.subscribe("#", lambda m: seen.append(m))

    def wait_sentinel(tag):
        sink.publish(SENTINEL, tag.encode(), qos=1)
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline and not any(m.topic == SENTINEL and m.payload == tag.encode()
                                                      for m in seen):
            time.sleep(0.02)
        settle()

    writes = set()
    for user in PEOPLE:
        c = make_client(user)
        for t in TOPICS:
            c.publish(t, f"w|{user}".encode(), qos=1)
        c.close()
        wait_sentinel(f"w-{user}")
    for m in seen:
        if m.payload.startswith(b"w|"):
            writes.add((m.payload.decode()[2:], m.topic))

    for t in TOPICS:
        sink.publish(t, b"retained", retain=True, qos=1)
    wait_sentinel("retained")
    reads = set()
    for user in PEOPLE:
        got: list = []
        c = make_client(user, subs=[("#", got.append)])
        wait_sentinel(f"sub-{user}")
        for t in TOPICS:
            sink.publish(t, b"live", qos=1)
        wait_sentinel(f"r-{user}")
        c.close()
        reads |= {(user, m.topic, m.retain) for m in got if m.topic != SENTINEL}
    for t in TOPICS:
        sink.publish(t, b"", retain=True, qos=1)
    sink.close()
    return writes, reads


@pytest.fixture(scope="module")
def real(mosquitto):
    b = mosquitto(users=USERS, acl=ACL)

    def make_client(user, subs=()):
        bus = MqttBus(b.host, b.tcp_port, client_id=f"{user}-{uuid.uuid4().hex[:6]}", username=user,
                      password=USERS[user])
        for pattern, cb in subs:
            bus.subscribe(pattern, cb)
        assert bus.connect(), bus.last_error
        time.sleep(0.15)  # let the SUBSCRIBE land
        return bus

    return measure(make_client, settle=lambda: time.sleep(0.3))


@pytest.fixture(scope="module")
def memory():
    broker = InMemoryBroker(acl=ACL, users=USERS)

    def make_client(user, subs=()):
        bus = broker.client(f"{user}-{uuid.uuid4().hex[:6]}", user, USERS[user])
        for pattern, cb in subs:
            bus.subscribe(pattern, cb)
        assert bus.connect()
        return bus

    result = measure(make_client, settle=lambda: None)
    assert not broker.errors
    return result


def test_writes_match(real, memory):
    assert real[0] == memory[0]


def test_reads_match(real, memory):
    assert real[1] == memory[1]


def test_rights_are_the_documented_ones(real):
    writes, reads = real
    assert {t for u, t in writes if u == "alpha"} == {
        "bdusty/v1/up/alpha/bridge/friends", "bdusty/v1/up/alpha/chan/family", "bdusty/v1/up/alpha",
        "bdusty/v1/status/alpha"}
    assert {t for u, t in writes if u == "viewer"} == set()          # PLAN §5.3 case 13
    assert {t for u, t in writes if u == "recorder"} == set()
    assert {t for u, t in writes if u == "relay"} == {t for t in TOPICS if t.startswith("bdusty/v1/")}
    assert {t for u, t, r in reads if u == "alpha"} == {"bdusty/v1/down/alpha/bridge/friends",
                                                       "bdusty/v1/notice/alpha"}
    viewer_reads = {t for u, t, r in reads if u == "viewer"}
    assert "bdusty/v1/up/bravo/bridge/friends" in viewer_reads and "bdusty/v1/status/alpha" in viewer_reads
    assert not any(t.startswith(("bdusty/v1/down/", "bdusty/v1/notice/")) for t in viewer_reads)
    recorder_reads = {t for u, t, r in reads if u == "recorder"}     # uplinks, nothing else
    assert "bdusty/v1/up/bravo/bridge/friends" in recorder_reads
    assert all(t.startswith("bdusty/v1/up/") for t in recorder_reads)
    assert ("alpha", "bdusty/v1/down/alpha/bridge/friends", True) in reads   # retained delivered
    assert ("alpha", "bdusty/v1/down/alpha/bridge/friends", False) in reads  # and live
