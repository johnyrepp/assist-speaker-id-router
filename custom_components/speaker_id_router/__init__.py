from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DOMAIN

PLATFORMS = ["conversation", "tts"]
_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    _LOGGER.debug("SID-DIAG setup: mode=%r shared_slots=%s satellite_overrides=%s",
                    entry.options.get("mode", "shared"), sorted(entry.options.get("profiles", {})),
                    sorted(entry.options.get("satellite_overrides", {})))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    _LOGGER.debug("SID-DIAG setup complete")
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Migrate 0.1.x entries without discarding the old agent choices."""
    if entry.version < 2:
        options = dict(entry.options)
        old = entry.data
        profiles = dict(options.get("profiles", {}))
        profiles.setdefault("p1", {
            "enabled": True,
            "name": "Pepa",
            "speaker_id": "pepa",
            "agent": old.get("pepa_agent", "conversation.gemini_pepa"),
            "tts_engine": "",
            "tts_voice": "",
        })
        profiles.setdefault("p2", {
            "enabled": True,
            "name": "Pavlína",
            "speaker_id": "pavlina",
            "agent": old.get("pavlina_agent", "conversation.gemini_pavlina"),
            "tts_engine": "",
            "tts_voice": "",
        })
        profiles.setdefault("default", {
            "enabled": True,
            "name": "Výchozí",
            "speaker_id": "",
            "agent": old.get("default_agent", "conversation.gemini_default"),
            "tts_engine": "",
            "tts_voice": "",
        })
        options["profiles"] = profiles
        options.setdefault("mode", "shared")
        options.setdefault("satellite_overrides", {})
        hass.config_entries.async_update_entry(entry, version=2, options=options)
    return True
