from __future__ import annotations

import asyncio
import json

from bdusty.radio import ChannelMessage, Radio, TelemetryReading, is_public_channel, match_channel
from bdusty.radio.base import ChannelInfo, REASON_NO_SUCH_CHANNEL, REASON_NOT_STARTED, REASON_TOO_LONG
from bdusty.radio.fake import FakeRadio

SCRIPT = {
    "info": {"name": "BaseStation"},
    "channels": ["Public", "bdusty", {"idx": 5, "name": "#Family"}],
    "events": [
        {"type": "channel", "channel": "bdusty", "sender": "Bob", "text": "hello",
         "sender_timestamp": 1765000000, "path_len": 2},
        {"type": "telemetry", "node": "GardenSensor", "readings": [{"channel": 1, "type": "t", "value": 1}]},
        {"channel": "family", "sender": "Ann", "text": "case-insensitive name"},
    ],
    "readings": {"GardenSensor": [{"channel": 1, "type": "temperature", "value": 21.5}]},
}


def run(coro):
    return asyncio.run(coro)


def test_fake_radio_plays_script_and_records_sends():
    events = []
    radio = FakeRadio(SCRIPT, clock=lambda: 1765000100.5)
    assert isinstance(radio, Radio)

    async def go():
        async def on_event(ev):
            events.append(ev)
        assert (await radio.send_channel("bdusty", "x")).reason == REASON_NOT_STARTED
        await radio.start(on_event)
        await radio.wait_played()
        r1 = await radio.send_channel("bdusty", "[bravo] Bob: hi")
        r2 = await radio.send_channel("Nope", "x")
        r3 = await radio.send_channel("bdusty", "x" * 131)
        info, chans = await radio.info(), await radio.channels()
        reading = await radio.request_readings("GardenSensor", "pw")
        missing = await radio.request_readings("Ghost")
        await radio.stop()
        await radio.stop()
        return r1, r2, r3, info, chans, reading, missing

    r1, r2, r3, info, chans, reading, missing = run(go())
    assert events[0] == ChannelMessage(1, "bdusty", "Bob", "hello", 1765000000, 2, 1765000100.5)
    assert isinstance(events[1], TelemetryReading) and events[1].node == "GardenSensor"
    assert events[2].channel_name == "#Family" and events[2].channel_idx == 5
    assert (r1.ok, r1.tx_count_before, r1.tx_count_after) == (True, 0, 1)
    assert (r2.ok, r2.reason) == (False, REASON_NO_SUCH_CHANNEL)
    assert (r3.ok, r3.reason) == (False, REASON_TOO_LONG)
    assert [(s.channel, s.text) for s in radio.sent] == [("bdusty", "[bravo] Bob: hi")]
    assert info.name == "BaseStation" and info.bw == 62.5 and info.cr == 5
    assert [c.name for c in chans] == ["Public", "bdusty", "#Family"]
    assert reading.readings[0]["value"] == 21.5 and missing is None
    assert radio.requests == [("GardenSensor", "pw"), ("Ghost", "")]


def test_echo_and_failure_modes():
    events = []
    radio = FakeRadio({"channels": ["bdusty"]}, echo_sends=True, clock=lambda: 10.0)

    async def go():
        async def on_event(ev):
            events.append(ev)
        await radio.start(on_event)
        await radio.send_channel("bdusty", "[bravo] Bob: hi")
        radio.fail_reason = "radio_error"
        bad = await radio.send_channel("bdusty", "again")
        await radio.hear("bdusty", "Ann", "typed by hand")
        await radio.stop()
        return bad

    bad = run(go())
    assert events[0].sender == "BaseStation" and events[0].text == "[bravo] Bob: hi"
    assert (bad.ok, bad.reason, bad.tx_count_before, bad.tx_count_after) == (False, "radio_error", 1, 1)
    assert events[-1].text == "typed by hand"


def test_example_script_loads(tmp_path):
    from pathlib import Path
    example = Path(__file__).resolve().parents[2] / "examples" / "demo.fake.json"
    radio = FakeRadio.from_file(example)
    assert radio.events and json.loads(example.read_text())


def test_channel_matching_helpers():
    chans = [ChannelInfo(0, "Public"), ChannelInfo(1, "#bdusty"), ChannelInfo(2, "bdusty")]
    assert match_channel("bdusty", chans).idx == 2      # exact wins
    assert match_channel("BDUSTY", chans).idx == 1      # then case/# insensitive, first slot
    assert match_channel("none", chans) is None
    assert is_public_channel("Public") and is_public_channel("#public") and not is_public_channel("pub")
