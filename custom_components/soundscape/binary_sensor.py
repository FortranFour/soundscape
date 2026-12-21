"""One binary sensor per kind of sound, for automations."""
from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.util import dt as dt_util

from .const import DOMAIN, SENSOR_CLASSES
from .entity import SoundscapeEntity
from .fusion import AIR, CLASSES


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    hub = hass.data[DOMAIN]
    async_add_entities(Heard(hub, cls) for cls in SENSOR_CLASSES)


class Heard(SoundscapeEntity, BinarySensorEntity):
    # What and where stay in history; the working detail (confidence, evidence, levels) does not.
    _unrecorded_attributes = frozenset({
        "detail", "compass", "bearing", "conf", "evidence",
        "last_detail", "last_compass", "last_conf", "last_evidence", "last_levels", "last_seconds"})

    def __init__(self, hub, cls: str) -> None:
        super().__init__(hub, cls)
        self._cls = cls
        self._attr_name = CLASSES[cls][0] if cls != "tiltrotor" else "Osprey"
        self._attr_icon = CLASSES[cls][1]
        self._was: dict = {}

    def _events(self):
        match = AIR if self._cls == "aircraft" else (self._cls,)
        return [e for e in self.hub.fusion.active.values() if e.cls in match]

    def _value(self):
        ev = self._events()
        if ev:
            # Remembered after the sound has gone, so that what set the sensor off can still be read.
            e, d = ev[0], ev[0].as_dict()
            self._was = {
                "last_heard": dt_util.utc_from_timestamp(e.start).isoformat(timespec="seconds"),
                "last_seconds": round(e.last - e.start),
                **{f"last_{k}": d[k] for k in ("label", "detail", "mic", "compass", "conf", "evidence", "levels")},
            }
        # Not the microphone: a sound heard at several moves between them from second to second.
        return (bool(ev), ev[0].label if ev else None)

    @property
    def is_on(self) -> bool:
        return bool(self._events())

    @property
    def extra_state_attributes(self):
        ev = self._events()
        if not ev:
            return dict(self._was)
        d = ev[0].as_dict()
        return {k: d[k] for k in ("label", "detail", "mic", "compass", "bearing", "conf", "evidence")}
