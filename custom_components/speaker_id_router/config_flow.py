from __future__ import annotations

import voluptuous as vol

from homeassistant.exceptions import HomeAssistantError
from homeassistant.components import tts

from homeassistant import config_entries
from homeassistant.helpers import selector

from .const import (
    CONF_MODE,
    CONF_PROFILES,
    CONF_SATELLITE_OVERRIDES,
    DEFAULT_PROFILE,
    DOMAIN,
    MODE_PER_SATELLITE,
    MODE_SHARED,
    PROFILE_KEYS,
)


def _voice_options(hass, engine_id: str) -> list[dict[str, str]]:
    """Return voice choices exposed by the selected TTS engine."""
    if not hass or not engine_id:
        return []
    try:
        engine = tts.get_engine_instance(hass, engine_id)
    except (HomeAssistantError, KeyError, AttributeError):
        return []
    if engine is None:
        return []

    voices: dict[str, str] = {}
    # Standard HA TTS entities expose voices through this callback.
    getter = getattr(engine, "async_get_supported_voices", None)
    if getter:
        languages = {
            "cs-CZ", "cs", getattr(engine, "default_language", "cs-CZ")
        }
        for language in languages:
            try:
                for voice in getter(language) or []:
                    voices[str(voice.voice_id)] = str(voice.name)
            except (AttributeError, HomeAssistantError, TypeError):
                continue

    # hasscc/hass-edge-tts publishes voice IDs as language entries, e.g.
    # cs-CZ-AntoninNeural, and accepts the selected ID as the `voice` option.
    if engine_id.startswith("tts.edge_tts"):
        for language in getattr(engine, "supported_languages", []) or []:
            if language.startswith(("cs-CZ-", "cs-")):
                voices[language] = language

    return [
        {"value": voice_id, "label": label}
        for voice_id, label in sorted(voices.items(), key=lambda item: item[1].casefold())
    ]


async def _speaker_options(hass) -> list[dict[str, str]]:
    """Load enrolled speakers through Assist Speaker ID's public HA service."""
    if not hass.services.has_service("speaker_id", "list_speakers"):
        return []
    try:
        response = await hass.services.async_call(
            "speaker_id", "list_speakers", {}, blocking=True, return_response=True
        )
    except (HomeAssistantError, KeyError, TypeError):
        return []

    items = response.get("speakers", []) if isinstance(response, dict) else response
    if not isinstance(items, list):
        return []

    choices: dict[str, str] = {}
    for item in items:
        if not isinstance(item, dict):
            continue
        # Current Assist Speaker ID returns speaker summaries. Accept the common
        # identifier aliases as a compatibility guard across integration versions.
        speaker_id = item.get("id") or item.get("speaker") or item.get("speaker_id")
        if not isinstance(speaker_id, str) or not speaker_id.strip():
            continue
        speaker_id = speaker_id.strip().casefold()
        name = item.get("name") or speaker_id
        choices[speaker_id] = str(name)

    return [
        {"value": speaker_id, "label": f"{name} ({speaker_id})"}
        for speaker_id, name in sorted(choices.items(), key=lambda pair: pair[1].casefold())
    ]


def _profile_schema(
    defaults: dict | None = None,
    hass=None,
    require_default: bool = True,
    speaker_options: list[dict[str, str]] | None = None,
) -> vol.Schema:
    """Build one profile editor; show voices only from that profile's TTS engine."""
    defaults = defaults or {}
    fields: dict = {}

    def optional_key(name: str, value):
        # Empty-string defaults are invalid for HA EntitySelector/SelectSelector.
        # Omitting the default lets an unconfigured profile remain truly optional.
        if value is not None and value != "":
            return vol.Optional(name, default=value)
        return vol.Optional(name)

    for key in PROFILE_KEYS:
        profile = defaults.get(key, {})
        is_default = key == DEFAULT_PROFILE
        enabled = bool(profile.get("enabled", is_default))
        fields[vol.Optional(f"{key}_enabled", default=enabled)] = selector.BooleanSelector()
        name = profile.get("name")
        name_key = vol.Optional(f"{key}_name", default=name) if name else vol.Optional(f"{key}_name")
        fields[name_key] = selector.TextSelector()
        if not enabled and not is_default:
            continue

        if not is_default:
            speaker_id = profile.get("speaker_id")
            choices = list(speaker_options or [])
            if speaker_id and all(item["value"] != speaker_id for item in choices):
                choices.append({
                    "value": speaker_id,
                    "label": f"Saved speaker — {speaker_id}",
                })
            speaker_key = optional_key(f"{key}_speaker_id", speaker_id)
            if choices:
                fields[speaker_key] = selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=choices, mode=selector.SelectSelectorMode.DROPDOWN
                    )
                )
            else:
                # Keep a fallback for installations where Assist Speaker ID is not
                # loaded yet; the user can still enter an ID manually.
                fields[speaker_key] = selector.TextSelector()

        agent = profile.get("agent")
        agent_key = (
            vol.Required(f"{key}_agent", default=agent)
            if is_default and require_default and agent
            else vol.Required(f"{key}_agent")
            if is_default and require_default
            else optional_key(f"{key}_agent", agent)
        )
        fields[agent_key] = selector.EntitySelector(
            selector.EntitySelectorConfig(domain="conversation")
        )

        engine_id = profile.get("tts_engine")
        engine_key = (
            vol.Required(f"{key}_tts_engine", default=engine_id)
            if is_default and require_default and engine_id
            else vol.Required(f"{key}_tts_engine")
            if is_default and require_default
            else optional_key(f"{key}_tts_engine", engine_id)
        )
        fields[engine_key] = selector.EntitySelector(
            selector.EntitySelectorConfig(domain="tts")
        )

        # HA config-flow selectors do not support dependent/dynamic options.
        # Filter by the engine already selected for this profile, never by all engines.
        voice_options = _voice_options(hass, engine_id) if engine_id else []
        current_voice = profile.get("tts_voice")
        if current_voice and all(item["value"] != current_voice for item in voice_options):
            voice_options.append({
                "value": current_voice,
                "label": f"Saved voice for this profile — {current_voice}",
            })
        voice_key = optional_key(f"{key}_tts_voice", current_voice)
        if voice_options:
            fields[voice_key] = selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=voice_options,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            )
        else:
            fields[voice_key] = selector.TextSelector()
    return vol.Schema(fields)


def _profiles_from_input(user_input: dict, existing: dict | None = None) -> dict:
    existing = existing or {}
    profiles = {}
    for key in PROFILE_KEYS:
        old = dict(existing.get(key, {}))
        enabled = bool(user_input.get(f"{key}_enabled", old.get("enabled", key == DEFAULT_PROFILE)))
        old["enabled"] = enabled
        old["name"] = user_input.get(f"{key}_name", old.get("name", ""))
        if enabled or key == DEFAULT_PROFILE:
            if key != DEFAULT_PROFILE:
                old["speaker_id"] = (user_input.get(f"{key}_speaker_id", old.get("speaker_id", "")) or "").strip().casefold()
            old["agent"] = user_input.get(f"{key}_agent", old.get("agent", "")) or ""
            old["tts_engine"] = user_input.get(f"{key}_tts_engine", old.get("tts_engine", "")) or ""
            old["tts_voice"] = (user_input.get(f"{key}_tts_voice", old.get("tts_voice", "")) or "").strip()
        profiles[key] = old
    profiles[DEFAULT_PROFILE]["speaker_id"] = ""
    profiles[DEFAULT_PROFILE]["enabled"] = True
    return profiles


def _profile_defaults(profiles: dict | None) -> dict:
    return profiles or {}


class SpeakerIDRouterConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 2

    async def async_step_user(self, user_input=None):
        if user_input is not None:
            await self.async_set_unique_id(DOMAIN)
            self._abort_if_unique_id_configured()
            # Keep the initial setup minimal; detailed profiles are configured
            # through the integration's Configure action.
            return self.async_create_entry(
                title="Assist Speaker ID Router",
                data={},
                options={
                    CONF_MODE: MODE_SHARED,
                    CONF_PROFILES: {},
                    CONF_SATELLITE_OVERRIDES: {},
                },
            )
        return self.async_show_form(step_id="user", data_schema=vol.Schema({}))

    @staticmethod
    def async_get_options_flow(config_entry):
        return SpeakerIDRouterOptionsFlow()


class SpeakerIDRouterOptionsFlow(config_entries.OptionsFlowWithReload):

    async def async_step_init(self, user_input=None):
        mode = self.config_entry.options.get(CONF_MODE, MODE_SHARED)
        menu_options = ["mode", "global_profiles"]
        if mode == MODE_PER_SATELLITE:
            menu_options.append("satellite_profiles")
        # Pass explicit labels instead of relying on menu translation lookup.
        # This keeps the three menu entries visible even when HA has stale or
        # incomplete cached translations for this options flow.
        menu_labels = {
            "mode": "Satellite mode",
            "global_profiles": "Shared voice profiles",
            "satellite_profiles": "Per-satellite voice profiles",
        }
        return self.async_show_menu(
            step_id="init",
            menu_options={key: menu_labels[key] for key in menu_options},
        )

    async def async_step_mode(self, user_input=None):
        if user_input is not None:
            options = dict(self.config_entry.options)
            options[CONF_MODE] = user_input[CONF_MODE]
            return self.async_create_entry(title="", data=options)
        return self.async_show_form(
            step_id="mode",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_MODE,
                        default=self.config_entry.options.get(CONF_MODE, MODE_SHARED),
                    ): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=[
                                {"value": MODE_SHARED, "label": "Shared profiles for all satellites"},
                                {"value": MODE_PER_SATELLITE, "label": "Separate profiles for each satellite"},
                            ],
                            mode=selector.SelectSelectorMode.DROPDOWN,
                        )
                    )
                }
            ),
        )

    async def async_step_global_profiles(self, user_input=None):
        options = dict(self.config_entry.options)
        if user_input is not None:
            options[CONF_PROFILES] = _profiles_from_input(
                user_input, options.get(CONF_PROFILES, {})
            )
            return self.async_create_entry(title="", data=options)
        return self.async_show_form(
            step_id="global_profiles",
            data_schema=_profile_schema(
                _profile_defaults(options.get(CONF_PROFILES)), self.hass,
                speaker_options=await _speaker_options(self.hass),
            ),
        )

    async def async_step_satellite_profiles(self, user_input=None):
        if user_input is not None:
            self._selected_satellite = user_input["satellite_entity"]
            return await self.async_step_satellite_profile_values()
        return self.async_show_form(
            step_id="satellite_profiles",
            data_schema=vol.Schema(
                {
                    vol.Required("satellite_entity"): selector.EntitySelector(
                        selector.EntitySelectorConfig(domain="assist_satellite")
                    )
                }
            ),
        )

    async def async_step_satellite_profile_values(self, user_input=None):
        options = dict(self.config_entry.options)
        overrides = dict(options.get(CONF_SATELLITE_OVERRIDES, {}))
        satellite_entity = self._selected_satellite
        if user_input is not None:
            overrides[satellite_entity] = _profiles_from_input(
                user_input, overrides.get(satellite_entity, {})
            )
            options[CONF_SATELLITE_OVERRIDES] = overrides
            return self.async_create_entry(title="", data=options)
        return self.async_show_form(
            step_id="satellite_profile_values",
            data_schema=_profile_schema(
                overrides.get(satellite_entity, {}), self.hass,
                require_default=False,
                speaker_options=await _speaker_options(self.hass),
            ),
            description_placeholders={"satellite": satellite_entity},
        )
