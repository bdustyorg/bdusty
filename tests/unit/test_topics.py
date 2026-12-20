from __future__ import annotations

import pytest
from bdusty import topics


def test_station_subscriptions_and_publish_rights():
    assert topics.station_subscriptions("alpha") == ["bdusty/v1/down/alpha/bridge/+", "bdusty/v1/notice/alpha"]
    assert topics.station_may_publish("alpha", "bdusty/v1/up/alpha/bridge/friends")
    assert topics.station_may_publish("alpha", "bdusty/v1/status/alpha")
    assert not topics.station_may_publish("alpha", "bdusty/v1/up/bravo/bridge/friends")
    assert not topics.station_may_publish("alpha", "bdusty/v1/down/alpha/bridge/friends")
    assert not topics.station_may_publish("alpha", "bdusty/v1/up/alpha/#")


def test_slug():
    assert topics.slug("#Garden Pi/2") == "garden-pi-2"
    assert topics.slug("+#") == "unnamed"
    assert topics.slug("x" * 60) == "x" * 48
    assert topics.slug("Grüße") == "gr-e"


def test_bridge_names_may_be_reserved_words():
    assert topics.check_bridge_name("relay") == "relay"
    with pytest.raises(topics.TopicError):
        topics.up_bridge("alpha", "Friends")


@pytest.mark.parametrize("f,ok", [("a/#", True), ("#", True), ("a/+/c", True), ("a#", False),
                                  ("a/#/b", False), ("a+/b", False), ("", False)])
def test_filter_validation(f, ok):
    assert topics.is_valid_filter(f) is ok


def test_trailing_newline_rejected():
    for bad in ("alpha\n", "hub\n", "viewer\n"):
        with pytest.raises(topics.TopicError):
            topics.check_name(bad)
        with pytest.raises(topics.TopicError):
            topics.check_network_name(bad)
    for bad_topic in (
        "bdusty/v1/status/alpha\n",
        "bdusty/v1/up/alpha/bridge/friends\n",
        "bdusty/v1/notice/alpha\n",
    ):
        with pytest.raises(topics.TopicError):
            topics.parse(bad_topic)
        assert not topics.station_may_publish("alpha", bad_topic)
