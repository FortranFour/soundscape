"""What the entities write, and what the recorder keeps of it."""
from types import SimpleNamespace

import pytest

pytest.importorskip("homeassistant")

from custom_components.soundscape.binary_sensor import Heard  # noqa: E402
from custom_components.soundscape.sensor import NowHearing  # noqa: E402


def _ev(id_, label, mic, conf):
    return SimpleNamespace(id=id_, label=label, mic=mic, conf=conf, cls=label.lower())


def _hub(*events):
    return SimpleNamespace(entry=SimpleNamespace(entry_id="x"),
                           fusion=SimpleNamespace(active={e.id: e for e in events}))


def test_now_hearing_ignores_reordering():
    bird, plane = _ev(1, "Bird", "front", 0.7), _ev(2, "Aircraft", "backyard", 0.6)
    hub = _hub(bird, plane)
    s = NowHearing(hub)
    first = s._value()
    plane.conf = 0.65                      # confidences move, the order does not change what is shown
    assert s._value() == first
    plane.conf = 0.9                       # a different sound is now on top: that is a change
    assert s._value() != first and s.native_value == "Aircraft"
    moved = s._value()
    plane.mic = "front"                    # placed at another microphone: not a reason to write
    assert s._value() == moved
    hub.fusion.active.pop(1)               # a sound ends: a change
    assert s._value()[1] == frozenset({2})


def test_heard_ignores_microphone_changes():
    bird = _ev(1, "House Finch", "front", 0.7)
    bird.cls = "bird"
    h = Heard(_hub(bird), "bird")
    h._events = lambda: [bird]
    bird.as_dict = lambda: {k: getattr(bird, k, None) for k in ("label", "mic", "conf")} | {
        "detail": None, "compass": None, "evidence": [], "levels": {}}
    bird.start = bird.last = 0.0
    first = h._value()
    bird.mic = "driveway"
    assert h._value() == first


def test_recorder_keeps_only_what_and_where():
    assert NowHearing._unrecorded_attributes == {"sounds"}
    kept = {"label", "mic", "last_heard", "last_label", "last_mic"}
    assert not kept & Heard._unrecorded_attributes
    assert {"evidence", "last_evidence", "last_levels", "conf"} <= Heard._unrecorded_attributes
