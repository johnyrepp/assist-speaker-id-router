from __future__ import annotations

import logging
from typing import Any

from homeassistant.components import tts
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    CONF_PROFILES,
    CONF_SATELLITE_OVERRIDES,
    DEFAULT_PROFILE,
    CONF_MODE,
    MODE_PER_SATELLITE,
)
from .marker import extract_marker

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities([SpeakerIDRouterTTSEntity(hass, entry)])


def _profile_set_for_satellite(hass: HomeAssistant, entry: ConfigEntry, satellite_key: str) -> dict:
    options = entry.options
    if options.get(CONF_MODE) == MODE_PER_SATELLITE:
        registry = er.async_get(hass)
        for satellite_entity, profiles in options.get(CONF_SATELLITE_OVERRIDES, {}).items():
            registry_entry = registry.async_get(satellite_entity)
            registered_device_id = registry_entry.device_id if registry_entry else None
            if satellite_key == satellite_entity or (
                registered_device_id and satellite_key == registered_device_id
            ):
                global_profiles = options.get(CONF_PROFILES, {})
                merged_profiles = {}
                for profile_key in set(global_profiles) | set(profiles):
                    merged = dict(global_profiles.get(profile_key, {}))
                    for field, value in profiles.get(profile_key, {}).items():
                        if value is not None and value != "":
                            merged[field] = value
                    merged_profiles[profile_key] = merged
                return merged_profiles
    profiles = options.get(CONF_PROFILES, {})
    if profiles:
        return profiles
    # No user-specific defaults: configure TTS engines and voices in the options flow.
    return {}


class SpeakerIDRouterTTSEntity(tts.TextToSpeechEntity):
    """TTS dispatcher that selects a configured provider from the hidden profile marker."""

    _attr_has_entity_name = True
    _attr_name = "Speaker ID Router"
    _attr_default_language = "cs-CZ"
    _attr_supported_languages = ["cs-CZ", "cs"]
    _attr_supported_options: list[str] = []

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.entry = entry
        self._attr_unique_id = f"{entry.entry_id}_tts"
        languages: set[str] = set()
        for profile_set in [
            entry.options.get(CONF_PROFILES, {}),
            *entry.options.get(CONF_SATELLITE_OVERRIDES, {}).values(),
        ]:
            for profile in profile_set.values():
                engine_id = profile.get("tts_engine")
                if not engine_id:
                    continue
                engine = tts.get_engine_instance(hass, engine_id)
                if engine is not None:
                    try:
                        engine_languages = getattr(engine, "supported_languages", []) or []
                    except (AttributeError, HomeAssistantError):
                        engine_languages = []
                    for engine_language in engine_languages:
                        languages.add(engine_language)
                        languages.add(engine_language.split("-", 1)[0])
        self._attr_supported_languages = sorted(languages) or ["cs-CZ", "cs"]
        configured_language = hass.config.language
        if configured_language in self._attr_supported_languages:
            self._attr_default_language = configured_language
        else:
            base_language = configured_language.split("-", 1)[0]
            self._attr_default_language = next(
                (
                    language
                    for language in self._attr_supported_languages
                    if language.split("-", 1)[0] == base_language
                ),
                self._attr_supported_languages[0],
            )

    async def async_get_tts_audio(
        self, message: str, language: str, options: dict[str, Any]
    ) -> tts.TtsAudioType:
        profile_key, satellite_key, clean_message = extract_marker(message)
        _LOGGER.debug("SID-DIAG TTS entered: router=%s marker_profile=%r satellite=%r",
                        self.entity_id, profile_key, satellite_key)
        if not profile_key:
            _LOGGER.warning(
                "TTS request arrived without Speaker ID Router marker; using default profile. "
                "Ensure the Assist pipeline uses the Speaker ID Router TTS entity."
            )
            profile_key = DEFAULT_PROFILE
            satellite_key = "no-satellite"

        profiles = _profile_set_for_satellite(self.hass, self.entry, satellite_key)
        default_profile = profiles.get(DEFAULT_PROFILE) or {}
        profile = profiles.get(profile_key) or default_profile
        engine_id = profile.get("tts_engine") or default_profile.get("tts_engine")
        if not engine_id or engine_id == self.entity_id:
            raise HomeAssistantError(
                f"Speaker ID Router: pro profil {profile_key} není nastaven TTS engine."
            )

        _LOGGER.debug(
            "TTS profile routing: profile=%s satellite=%s engine=%s voice=%s",
            profile_key, satellite_key, engine_id, profile.get("tts_voice") or "provider default",
        )
        engine = tts.get_engine_instance(self.hass, engine_id)
        if engine is None:
            raise HomeAssistantError(
                f"Speaker ID Router: TTS engine {engine_id} není dostupný."
            )

        engine_options = dict(getattr(engine, "default_options", {}) or {})
        voice = profile.get("tts_voice")
        if not voice and engine_id == default_profile.get("tts_engine"):
            voice = default_profile.get("tts_voice")
        _LOGGER.debug("SID-DIAG TTS selected: profile=%s engine=%r voice=%r",
                        profile_key, engine_id, voice)
        supported_options = getattr(engine, "supported_options", None) or []
        if voice and "voice" in supported_options:
            engine_options["voice"] = voice
        elif voice:
            _LOGGER.warning(
                "TTS engine %s does not expose a 'voice' option; configured voice is ignored",
                engine_id,
            )

        target_language = language
        target_languages = getattr(engine, "supported_languages", []) or []
        if target_languages and language not in target_languages:
            base_language = language.split("-", 1)[0]
            matching_language = next(
                (item for item in target_languages if item.split("-", 1)[0] == base_language),
                None,
            )
            target_language = matching_language or getattr(engine, "default_language", language)

        try:
            if hasattr(engine, "internal_async_get_tts_audio"):
                extension, audio = await engine.internal_async_get_tts_audio(
                    clean_message, target_language, engine_options
                )
            else:
                extension, audio = await engine.async_get_tts_audio(
                    clean_message, target_language, engine_options
                )
        except (HomeAssistantError, OSError, ValueError):
            _LOGGER.exception("TTS forwarding to %s failed", engine_id)
            raise

        if extension is None or audio is None:
            raise HomeAssistantError(
                f"Speaker ID Router: TTS engine {engine_id} nevrátil zvuk."
            )
        return extension, audio
