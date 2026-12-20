"""InMemoryBroker / InMemoryBus semantics and the ACL parser."""

from __future__ import annotations

import threading

import pytest
from bdusty import contracts_dir
from bdusty.bus import Acl, AclError, Bus, BusMessage, InMemoryBroker, MqttBus


class Inbox(list):
    def __call__(self, msg: BusMessage):
        self.append(msg)

    def topics(self):
        return [m.topic for m in self]


def test_implements_the_protocol():
    b = InMemoryBroker()
    assert isinstance(b.client("x"), Bus)
    assert isinstance(MqttBus("127.0.0.1", 18001, client_id="x"), Bus)


def test_wildcards_and_payload_types():
    b = InMemoryBroker()
    pub, sub = b.client("pub"), b.client("sub")
    inbox = Inbox()
    sub.subscribe("bdusty/v1/up/+/bridge/#", inbox)
    assert pub.connect() and sub.connect()
    pub.publish("bdusty/v1/up/alpha/bridge/friends", "text")
    pub.publish("bdusty/v1/up/alpha/chan/x", b"no")
    pub.publish("bdusty/v1/up/bravo/bridge/friends", b"\x00bytes")
    assert inbox == [BusMessage("bdusty/v1/up/alpha/bridge/friends", b"text", False),
                     BusMessage("bdusty/v1/up/bravo/bridge/friends", b"\x00bytes", False)]
    with pytest.raises(ValueError):
        pub.publish("a/#", b"x")
    with pytest.raises(ValueError):
        sub.subscribe("a/#/b", inbox)


def test_retained_delivered_on_subscribe_and_on_reconnect_and_cleared_by_empty_payload():
    b = InMemoryBroker()
    pub = b.client("pub")
    pub.connect()
    pub.publish("bdusty/v1/status/alpha", b"online", retain=True)
    late = b.client("late")
    inbox = Inbox()
    late.connect()
    late.subscribe("bdusty/v1/status/+", inbox)
    assert inbox == [BusMessage("bdusty/v1/status/alpha", b"online", True)]
    b.drop(late)
    b.reconnect(late)
    assert inbox[-1] == BusMessage("bdusty/v1/status/alpha", b"online", True) and len(inbox) == 2
    pub.publish("bdusty/v1/status/alpha", b"", retain=True)
    assert b.retained == {}


def test_last_will_fires_on_drop_not_on_close():
    b = InMemoryBroker()
    watcher, st = b.client("w"), b.client("alpha")
    inbox = Inbox()
    watcher.subscribe("bdusty/v1/status/#", inbox)
    watcher.connect()
    st.set_will("bdusty/v1/status/alpha", b"offline")
    st.connect()
    st.close()
    assert inbox == []
    st.connect()
    b.drop(st)
    assert inbox == [BusMessage("bdusty/v1/status/alpha", b"offline", False)]
    assert b.retained == {"bdusty/v1/status/alpha": b"offline"}
    assert not st.is_connected() and st.publish("bdusty/v1/status/alpha", b"x") is False


def test_fifo_delivery_without_recursion():
    """A callback that publishes does not reorder or nest deliveries."""
    b = InMemoryBroker()
    a, c = b.client("a"), b.client("c")
    order = []

    def on_up(msg):
        order.append(("a got", msg.payload))
        if msg.payload == b"1":
            a.publish("t/x", b"2")
            a.publish("t/x", b"3")
        order.append(("a done", msg.payload))

    a.subscribe("t/#", on_up)
    c.subscribe("t/#", lambda m: order.append(("c got", m.payload)))
    a.connect(), c.connect()
    c.publish("t/x", b"1")
    assert order == [("a got", b"1"), ("a done", b"1"), ("c got", b"1"),
                     ("a got", b"2"), ("a done", b"2"), ("c got", b"2"),
                     ("a got", b"3"), ("a done", b"3"), ("c got", b"3")]


def test_callback_errors_are_recorded_not_raised():
    b = InMemoryBroker()
    x, y = b.client("x"), b.client("y")
    good = Inbox()
    x.subscribe("t", lambda m: 1 / 0)
    y.subscribe("t", good)
    x.connect(), y.connect()
    x.publish("t", b"1")
    assert len(good) == 1 and isinstance(b.errors[0], ZeroDivisionError)


def test_on_connect_listener_runs_after_every_connect():
    b = InMemoryBroker()
    st = b.client("alpha")
    calls = []
    st.on_connect(lambda: calls.append(st.is_connected()))
    st.connect()
    b.drop(st)
    b.reconnect(st)
    assert calls == [True, True]


def test_broker_restart_reconnects_clients_and_loses_retained():
    b = InMemoryBroker()
    st, w = b.client("alpha"), b.client("w")
    st.set_will("bdusty/v1/status/alpha", b"offline")
    inbox, reconnects = Inbox(), []
    w.subscribe("#", inbox)
    st.on_connect(lambda: reconnects.append(1))
    st.connect(), w.connect()
    st.publish("bdusty/v1/status/alpha", b"online", retain=True)
    b.stop()
    assert not st.is_connected() and st.publish("x", b"y") is False and not st.connect()
    b.start()
    assert st.is_connected() and w.is_connected() and reconnects == [1, 1]
    assert b.retained == {}
    assert b"offline" not in [m.payload for m in inbox]  # no will: the broker itself went down


def test_session_takeover_drops_the_old_client():
    b = InMemoryBroker()
    old, new = b.client("alpha"), b.client("alpha")
    old.set_will("bdusty/v1/status/alpha", b"offline")
    old.connect()
    new.connect()
    assert new.is_connected() and not old.is_connected()
    assert b.retained["bdusty/v1/status/alpha"] == b"offline"


def test_auth():
    b = InMemoryBroker(users={"alpha": "pw"})
    assert not b.client("a", "alpha", "wrong").connect()
    assert not b.client("a").connect()
    assert b.client("a", "alpha", "pw").connect()


def test_threads_can_publish_concurrently():
    b = InMemoryBroker()
    sub = b.client("sub")
    inbox = Inbox()
    sub.subscribe("t/#", inbox)
    sub.connect()
    pubs = [b.client(f"p{i}") for i in range(4)]
    for p in pubs:
        p.connect()

    def work(p):
        for n in range(200):
            p.publish("t/x", str(n))

    threads = [threading.Thread(target=work, args=(p,)) for p in pubs]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(inbox) == 800


# --- ACL ---------------------------------------------------------------------

REF = (contracts_dir() / "relay" / "acl").read_text()


def acl_broker():
    users = {"relay": "r", "viewer": "v", "alpha": "a", "bravo": "b"}
    return InMemoryBroker(acl=REF, users=users), users


def test_acl_station_cannot_write_another_network_and_publish_is_dropped_silently():
    b, users = acl_broker()
    alpha = b.client("alpha", "alpha", users["alpha"])
    hub = b.client("relay", "relay", users["relay"])
    seen = Inbox()
    hub.subscribe("bdusty/v1/#", seen)
    alpha.connect(), hub.connect()
    assert alpha.publish("bdusty/v1/up/bravo/bridge/friends", b"forged") is True
    alpha.publish("bdusty/v1/up/alpha/bridge/friends", b"ok")
    assert seen.topics() == ["bdusty/v1/up/alpha/bridge/friends"]
    assert [r.topic for r in b.denied] == ["bdusty/v1/up/bravo/bridge/friends"]


def test_acl_read_filtering_applies_to_live_and_retained():
    b, users = acl_broker()
    hub = b.client("relay", "relay", users["relay"])
    hub.connect()
    hub.publish("bdusty/v1/down/bravo/bridge/friends", b"r", retain=True)
    hub.publish("bdusty/v1/down/alpha/bridge/friends", b"r", retain=True)
    alpha = b.client("alpha", "alpha", users["alpha"])
    got = Inbox()
    alpha.subscribe("#", got)
    alpha.connect()
    hub.publish("bdusty/v1/down/bravo/bridge/friends", b"live")
    hub.publish("bdusty/v1/notice/alpha", b"n")
    assert got.topics() == ["bdusty/v1/down/alpha/bridge/friends", "bdusty/v1/notice/alpha"]


def test_acl_viewer_cannot_publish_anything():
    b, users = acl_broker()
    viewer = b.client("viewer", "viewer", users["viewer"])
    viewer.connect()
    for t in ("bdusty/v1/up/viewer/bridge/x", "bdusty/v1/status/viewer", "bdusty/v1/up/alpha/bridge/f",
              "bdusty/v1/down/alpha/bridge/f"):
        viewer.publish(t, b"x")
    assert len(b.denied) == 4 and not b.retained


def test_acl_parser():
    acl = Acl.from_text("""
# comment
topic read anon/#
user u1
topic a/b
topic deny a/b/secret
pattern write x/%u/%c
""")
    assert acl.allows(None, "c", "anon/x", "read") and not acl.allows("u1", "c", "anon/x", "read")
    assert acl.allows("u1", "c", "a/b", "write")           # access defaults to readwrite
    assert not acl.allows("u1", "c", "a/b/secret", "read")  # deny is checked first
    assert acl.allows("u1", "cid", "x/u1/cid", "write") and not acl.allows("u1", "cid", "x/u2/cid", "write")
    assert not acl.allows(None, "cid", "x/None/cid", "write")
    with pytest.raises(AclError):
        Acl.from_text("bogus line")
    with pytest.raises(AclError):
        Acl.from_text("topic a/#/b")
