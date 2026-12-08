from __future__ import annotations

import base64
import logging
import uuid
from typing import Literal

from homeassistant.components import conversation
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import MATCH_ALL
from homeassistant.core import HomeAssistant
from homeassistant.helpers import intent
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers import entity_registry as er

from .const import (
    CONF_PROFILES,
    CONF_MODE,
    CONF_SATELLITE_OVERRIDES,
    DEFAULT_PROFILE,
    MODE_PER_SATELLITE,
    ROUTED_CONVERSATION_PREFIX,
)
from .marker import encode_marker

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities([SpeakerIDRouterEntity(entry)])


def _b64(value: str) -> str:
    return base64.urlsafe_b64encode(value.encode()).decode().rstrip("=")


def _unb64(value: str) -> str:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4)).decode()


def _unpack_conversation_id(value: str | None) -> tuple[str | None, str | None]:
    if not value or not value.startswith(ROUTED_CONVERSATION_PREFIX):
        return value, None
    try:
        _, _previous_agent, satellite_token, original_token = value.split("|", 3)
        return _unb64(original_token), _unb64(satellite_token)
    except (ValueError, UnicodeDecodeError):
        _LOGGER.warning("Invalid routed conversation ID; starting a fresh route")
        return None, None


def _pack_conversation_id(agent_id: str, satellite_key: str, original_id: str) -> str:
    return f"{ROUTED_CONVERSATION_PREFIX}{agent_id}|{_b64(satellite_key)}|{_b64(original_id)}"


def _profiles_for_request(
    hass: HomeAssistant, entry: ConfigEntry, user_input, satellite_key: str
) -> tuple[dict, str]:
    """Return the profile set for this request's stable satellite key."""
    options = entry.options
    if options.get(CONF_MODE) == MODE_PER_SATELLITE:
        overrides = options.get(CONF_SATELLITE_OVERRIDES, {})
        registry = er.async_get(hass)
        request_ids = {
            value
            for value in (user_input.satellite_id, user_input.device_id, satellite_key)
            if value and value != "no-satellite"
        }
        for satellite_entity, profiles in overrides.items():
            registry_entry = registry.async_get(satellite_entity)
            registered_device_id = registry_entry.device_id if registry_entry else None
            if satellite_entity in request_ids or (
                registered_device_id and registered_device_id in request_ids
            ):
                global_profiles = options.get(CONF_PROFILES, {})
                merged_profiles = {}
                for profile_key in set(global_profiles) | set(profiles):
                    merged = dict(global_profiles.get(profile_key, {}))
                    for field, value in profiles.get(profile_key, {}).items():
                        if value is not None and value != "":
                            merged[field] = value
                    merged_profiles[profile_key] = merged
                return merged_profiles, satellite_key
    profiles = options.get(CONF_PROFILES, {})
    if profiles:
        return profiles, satellite_key

    # No user-specific defaults: configure speaker IDs and agents in the options flow.
    return {}, satellite_key


class SpeakerIDRouterEntity(conversation.ConversationEntity):
    """Route each request to a configured conversation profile."""

    _attr_name = "Speaker ID Router"
    _attr_has_entity_name = True
    _attr_supports_streaming = False

    def __init__(self, entry: ConfigEntry) -> None:
        self.entry = entry
        self._attr_unique_id = entry.entry_id

    @property
    def supported_languages(self) -> list[str] | Literal["*"]:
        return MATCH_ALL

    async def async_process(
        self, user_input: conversation.ConversationInput
    ) -> conversation.ConversationResult:
        _LOGGER.debug(
            "SID-DIAG conversation entered: router=%s satellite=%r device=%r",
            self.entity_id, user_input.satellite_id, user_input.device_id,
        )
        speaker_id = None
        try:
            from custom_components.speaker_id.api import get_speaker

            speaker = get_speaker(self.hass)
            if speaker is not None:
                speaker_id = getattr(speaker, "speaker", None)
            _LOGGER.debug("SID-DIAG speaker lookup: result_present=%s speaker_id=%r",
                            speaker is not None, speaker_id)
        except Exception:
            _LOGGER.exception("Assist Speaker ID lookup failed; using fallback profile")

        original_id, previous_satellite_key = _unpack_conversation_id(
            user_input.conversation_id
        )
        satellite_key = (
            user_input.satellite_id
            or user_input.device_id
            or previous_satellite_key
            or "no-satellite"
        )
        profiles, satellite_key = _profiles_for_request(
            self.hass, self.entry, user_input, satellite_key
        )
        _LOGGER.debug(
            "SID-DIAG effective profiles: mode=%r satellite=%r profiles=%r",
            self.entry.options.get(CONF_MODE, "shared"), satellite_key,
            {key: {"enabled": profile.get("enabled", True),
                   "speaker_id": profile.get("speaker_id"),
                   "agent": profile.get("agent")}
             for key, profile in profiles.items()},
        )
        selected_key = DEFAULT_PROFILE
        if speaker_id:
            normalized_speaker = str(speaker_id).strip().casefold()
            for key, profile in profiles.items():
                if key == DEFAULT_PROFILE or not profile.get("enabled", True):
                    continue
                if (profile.get("speaker_id") or "").strip().casefold() == normalized_speaker:
                    selected_key = key
                    break

        default_profile = profiles.get(DEFAULT_PROFILE) or {}
        profile = profiles.get(selected_key) or default_profile
        target_agent = profile.get("agent") or default_profile.get("agent")
        _LOGGER.debug(
            "SID-DIAG selected: speaker_id=%r profile=%s configured_agent=%r target_agent=%r reason=%s",
            speaker_id, selected_key, profile.get("agent"), target_agent,
            ("no speaker in current run" if not speaker_id else
             "no enabled matching profile" if selected_key == DEFAULT_PROFILE else
             "matched speaker; agent fallback" if not profile.get("agent") else
             "matched speaker"),
        )
        if not target_agent or target_agent == self.entity_id:
            response = intent.IntentResponse(language=user_input.language)
            response.async_set_error(
                intent.IntentResponseErrorCode.UNKNOWN,
                "Speaker ID Router nemá nastaveného konverzačního agenta pro tento profil.",
            )
            return conversation.ConversationResult(response=response)

        if original_id is None:
            original_id = str(uuid.uuid4())
        routed_id = _pack_conversation_id(target_agent, satellite_key, original_id)

        _LOGGER.debug(
            "Routing speaker %s to profile %s / %s (satellite=%s)",
            speaker_id or "unknown", selected_key, target_agent, satellite_key,
        )

        try:
            result = await conversation.async_converse(
                hass=self.hass,
                text=user_input.text,
                conversation_id=routed_id,
                context=user_input.context,
                language=user_input.language,
                agent_id=target_agent,
                device_id=user_input.device_id,
                satellite_id=user_input.satellite_id,
                extra_system_prompt=user_input.extra_system_prompt,
            )
            _LOGGER.debug("SID-DIAG agent returned: target=%r profile=%s", target_agent, selected_key)
            # The marker is invisible in the chat transcript and is stripped by
            # the paired TTS entity before any provider receives the text.
            marker = encode_marker(selected_key, satellite_key)
            for speech_payload in result.response.speech.values():
                speech_text = speech_payload.get("speech")
                if speech_text:
                    speech_payload["speech"] = marker + speech_text
            for reprompt_payload in result.response.reprompt.values():
                reprompt_text = reprompt_payload.get("reprompt")
                if reprompt_text:
                    reprompt_payload["reprompt"] = marker + reprompt_text
            return result
        except Exception as err:
            _LOGGER.exception("Could not forward request to %s", target_agent)
            response = intent.IntentResponse(language=user_input.language)
            response.async_set_error(
                intent.IntentResponseErrorCode.UNKNOWN,
                f"Nelze předat požadavek asistentovi {target_agent}: {err}",
            )
            return conversation.ConversationResult(response=response, conversation_id=routed_id)
