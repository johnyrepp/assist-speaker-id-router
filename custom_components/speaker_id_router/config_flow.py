from __future__ import annotations

import voluptuous as vol

from homeassistant.exceptions import HomeAssistantError
from homeassistant.components import tts
from homeassistant import config_entries
from homeassistant.helpers import selector

from .const import (
    CONF_MODE, CONF_PROFILES, CONF_SATELLITE_OVERRIDES, DEFAULT_PROFILE,
    DOMAIN, MODE_PER_SATELLITE, MODE_SHARED, PROFILE_KEYS,
)

VOICE_SEPARATOR = "::"


async def _engine_voice_options(hass) -> list[dict[str, str]]:
    """Collect Czech voices from all configured TTS engines."""
    choices = {}
    if not hass:
        return []
    for engine_id in hass.states.async_entity_ids("tts"):
        try:
            engine = tts.get_engine_instance(hass, engine_id)
        except (HomeAssistantError, KeyError, AttributeError):
            continue
        if engine is None:
            continue
        state = hass.states.get(engine_id)
        engine_name = state.attributes.get("friendly_name", engine_id) if state else engine_id
        voices = {}
        getter = getattr(engine, "async_get_supported_voices", None)
        if getter:
            for language in {"cs-CZ", "cs", getattr(engine, "default_language", "cs-CZ")}:
                try:
                    result = getter(language)
                    if hasattr(result, "__await__"):
                        result = await result
                    for voice in result or []:
                        voices[str(voice.voice_id)] = str(voice.name)
                except (AttributeError, HomeAssistantError, TypeError):
                    continue
        if engine_id.startswith("tts.edge_tts"):
            for language in getattr(engine, "supported_languages", []) or []:
                if language.startswith(("cs-CZ-", "cs-")):
                    voices[language] = language
        for voice_id, voice_name in voices.items():
            value = f"{engine_id}{VOICE_SEPARATOR}{voice_id}"
            choices[value] = f"{engine_name} — {voice_name}"
    return [{"value": value, "label": label} for value, label in
            sorted(choices.items(), key=lambda item: item[1].casefold())]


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
    choices = {}
    for item in items:
        if not isinstance(item, dict):
            continue
        # The runtime API exposes the service speaker key as "speaker".
        # Prefer it over a database row "id", which may be numeric and cannot
        # match SpeakerResult.speaker.
        speaker_id = item.get("speaker") or item.get("speaker_id") or item.get("id")
        if isinstance(speaker_id, str) and speaker_id.strip():
            speaker_id = speaker_id.strip().casefold()
            choices[speaker_id] = str(item.get("name") or speaker_id)
    return [{"value": key, "label": f"{name} ({key})"} for key, name in
            sorted(choices.items(), key=lambda pair: pair[1].casefold())]


async def _profile_schema(profile: dict, hass, profile_key: str,
                    speaker_options: list[dict[str, str]],
                    require_default: bool = False) -> vol.Schema:
    """Build the editor for exactly one profile."""
    profile = profile or {}
    fields = {}
    if profile_key != DEFAULT_PROFILE:
        speaker_id = profile.get("speaker_id", "")
        choices = list(speaker_options)
        if speaker_id and all(item["value"] != speaker_id for item in choices):
            choices.append({"value": speaker_id, "label": f"Saved speaker — {speaker_id}"})
        key = vol.Optional("speaker_id", default=speaker_id) if speaker_id else vol.Optional("speaker_id")
        fields[key] = (selector.SelectSelector(selector.SelectSelectorConfig(
            options=choices, mode=selector.SelectSelectorMode.DROPDOWN))
            if choices else selector.TextSelector())
    name = profile.get("name", "")
    name_key = vol.Optional("name", default=name) if name else vol.Optional("name")
    fields[name_key] = selector.TextSelector()

    agent = profile.get("agent", "")
    agent_key = (vol.Required("agent", default=agent) if require_default and agent
                 else vol.Required("agent") if require_default
                 else vol.Optional("agent", default=agent) if agent else vol.Optional("agent"))
    fields[agent_key] = selector.EntitySelector(selector.EntitySelectorConfig(domain="conversation"))

    engine = profile.get("tts_engine", "")
    engine_key = (vol.Required("tts_engine", default=engine) if require_default and engine
                  else vol.Required("tts_engine") if require_default
                  else vol.Optional("tts_engine", default=engine) if engine else vol.Optional("tts_engine"))
    fields[engine_key] = selector.EntitySelector(selector.EntitySelectorConfig(domain="tts"))

    voice_options = await _engine_voice_options(hass)
    current_voice = profile.get("tts_voice", "")
    if current_voice and engine:
        current_value = f"{engine}{VOICE_SEPARATOR}{current_voice}"
        if all(item["value"] != current_value for item in voice_options):
            voice_options.append({"value": current_value, "label": f"{engine} — uložený hlas: {current_voice}"})
    if voice_options:
        current_value = f"{engine}{VOICE_SEPARATOR}{current_voice}" if engine and current_voice else None
        voice_key = (vol.Optional("tts_voice_choice", default=current_value)
                     if current_value else vol.Optional("tts_voice_choice"))
        fields[voice_key] = selector.SelectSelector(selector.SelectSelectorConfig(
            options=voice_options, mode=selector.SelectSelectorMode.DROPDOWN))
    else:
        voice_key = vol.Optional("tts_voice")
        fields[voice_key] = selector.TextSelector()
    return vol.Schema(fields)


def _clean_profile_input(user_input: dict, existing: dict, profile_key: str,
                         require_default: bool = False) -> dict:
    """Normalize one edited profile and validate engine/voice pairing."""
    profile = dict(existing or {})
    profile["enabled"] = True
    profile["name"] = (user_input.get("name", profile.get("name", "")) or "").strip()
    if profile_key != DEFAULT_PROFILE:
        profile["speaker_id"] = (user_input.get("speaker_id", profile.get("speaker_id", "")) or "").strip().casefold()
        if not profile["speaker_id"]:
            raise vol.Invalid("Speaker ID is required for this profile.")
    profile["agent"] = user_input.get("agent", profile.get("agent", "")) or ""
    profile["tts_engine"] = user_input.get("tts_engine", profile.get("tts_engine", "")) or ""
    choice = user_input.get("tts_voice_choice")
    if choice:
        if VOICE_SEPARATOR not in choice:
            raise vol.Invalid("Invalid TTS voice selection.")
        engine_id, voice_id = choice.split(VOICE_SEPARATOR, 1)
        if engine_id != profile["tts_engine"]:
            raise vol.Invalid("Vybraný hlas nepatří ke zvolenému TTS enginu. Vyber hlas označený stejným enginem.")
        profile["tts_voice"] = voice_id
    else:
        selected_engine = profile["tts_engine"]
        previous_engine = existing.get("tts_engine", "")
        if selected_engine != previous_engine:
            profile["tts_voice"] = ""
        else:
            profile["tts_voice"] = (user_input.get("tts_voice", profile.get("tts_voice", "")) or "").strip()
    if require_default and not profile["agent"]:
        raise vol.Invalid("Default profile requires a conversation agent.")
    if require_default and not profile["tts_engine"]:
        raise vol.Invalid("Default profile requires a TTS engine.")
    if require_default:
        profile["enabled"] = True
        profile["speaker_id"] = ""
    return profile


def _available_profile_key(profiles: dict) -> str | None:
    for key in PROFILE_KEYS[1:]:
        if not profiles.get(key, {}).get("enabled", False):
            return key
    return None


def _satellite_profile_override(profile: dict, shared_profile: dict) -> dict:
    """Store only values that differ from the shared profile."""
    if profile.get("enabled") is False:
        return {"enabled": False}
    override = {}
    for field, value in profile.items():
        if field == "enabled":
            if value is not shared_profile.get(field, True):
                override[field] = value
        elif value != shared_profile.get(field):
            override[field] = value
    return override


class SpeakerIDRouterConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 2

    async def async_step_user(self, user_input=None):
        if user_input is not None:
            await self.async_set_unique_id(DOMAIN)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title="Assist Speaker ID Router", data={},
                options={CONF_MODE: MODE_SHARED, CONF_PROFILES: {}, CONF_SATELLITE_OVERRIDES: {}},
            )
        return self.async_show_form(step_id="user", data_schema=vol.Schema({}))

    @staticmethod
    def async_get_options_flow(config_entry):
        return SpeakerIDRouterOptionsFlow()


class SpeakerIDRouterOptionsFlow(config_entries.OptionsFlowWithReload):
    async def async_step_init(self, user_input=None):
        mode = self.config_entry.options.get(CONF_MODE, MODE_SHARED)
        menu = {"mode": "Satellite mode", "global_profiles": "Shared voice profiles"}
        if mode == MODE_PER_SATELLITE:
            menu["satellite_profiles"] = "Per-satellite voice profiles"
        return self.async_show_menu(step_id="init", menu_options=menu)

    async def async_step_mode(self, user_input=None):
        if user_input is not None:
            options = dict(self.config_entry.options)
            options[CONF_MODE] = user_input[CONF_MODE]
            return self.async_create_entry(title="", data=options)
        return self.async_show_form(step_id="mode", data_schema=vol.Schema({
            vol.Required(CONF_MODE, default=self.config_entry.options.get(CONF_MODE, MODE_SHARED)):
                selector.SelectSelector(selector.SelectSelectorConfig(options=[
                    {"value": MODE_SHARED, "label": "Shared profiles for all satellites"},
                    {"value": MODE_PER_SATELLITE, "label": "Separate profiles for each satellite"},
                ], mode=selector.SelectSelectorMode.DROPDOWN))
        }))

    def _profiles_for_scope(self) -> dict:
        options = self.config_entry.options
        if self._profile_scope == "satellite":
            # Present inherited shared profiles alongside satellite overrides.
            merged = {
                key: dict(profile)
                for key, profile in options.get(CONF_PROFILES, {}).items()
            }
            for key, override in options.get(CONF_SATELLITE_OVERRIDES, {}).get(
                self._selected_satellite, {}
            ).items():
                profile = dict(merged.get(key, {}))
                profile.update({
                    field: value for field, value in override.items()
                    if value is not None and value != ""
                })
                merged[key] = profile
            return merged
        return options.get(CONF_PROFILES, {})

    async def async_step_global_profiles(self, user_input=None):
        self._profile_scope = "global"
        return await self.async_step_profile_overview()

    async def async_step_profile_overview(self, user_input=None):
        profiles = self._profiles_for_scope()
        menu = {"select_profile": "Edit or delete a profile", "add_profile": "Add profile"}
        return self.async_show_menu(step_id="profile_overview", menu_options=menu)

    async def async_step_select_profile(self, user_input=None):
        if user_input is not None:
            self._selected_profile_key = user_input["profile"]
            return await self.async_step_profile_action()
        profiles = self._profiles_for_scope()
        choices = []
        for key in PROFILE_KEYS:
            profile = profiles.get(key, {})
            if key == DEFAULT_PROFILE or profile.get("enabled", False):
                label = profile.get("name") or ("Default" if key == DEFAULT_PROFILE else key.upper())
                choices.append({"value": key, "label": label})
        return self.async_show_form(step_id="select_profile", data_schema=vol.Schema({
            vol.Required("profile"): selector.SelectSelector(selector.SelectSelectorConfig(
                options=choices, mode=selector.SelectSelectorMode.DROPDOWN))
        }))

    async def async_step_profile_action(self, user_input=None):
        key = self._selected_profile_key
        menu = {"edit_profile": "Edit profile"}
        if key != DEFAULT_PROFILE:
            menu["delete_profile"] = "Delete profile"
        return self.async_show_menu(step_id="profile_action", menu_options=menu)

    async def async_step_add_profile(self, user_input=None):
        profiles = self._profiles_for_scope()
        key = _available_profile_key(profiles)
        if key is None:
            return self.async_abort(reason="no_profile_slots")
        self._selected_profile_key = key
        self._adding_profile = True
        return await self.async_step_edit_profile()

    async def async_step_edit_profile(self, user_input=None):
        key = self._selected_profile_key
        options = dict(self.config_entry.options)
        profiles = self._profiles_for_scope()
        if user_input is not None:
            existing = profiles.get(key, {})
            try:
                profile = _clean_profile_input(
                    user_input, existing, key,
                    require_default=(self._profile_scope == "global" and key == DEFAULT_PROFILE),
                )
            except vol.Invalid as err:
                return self.async_show_form(
                    step_id="edit_profile",
                    data_schema=await _profile_schema(existing, self.hass, key, await _speaker_options(self.hass),
                                                require_default=(self._profile_scope == "global" and key == DEFAULT_PROFILE)),
                    errors={"base": "invalid_profile"},
                    description_placeholders={"error": str(err)},
                )
            profiles = dict(profiles)
            profiles[key] = profile
            if self._profile_scope == "satellite":
                # Store only this satellite's overrides. Never copy inherited
                # shared profiles into the satellite override map.
                overrides = dict(options.get(CONF_SATELLITE_OVERRIDES, {}))
                satellite_profiles = dict(
                    overrides.get(self._selected_satellite, {})
                )
                shared_profile = options.get(CONF_PROFILES, {}).get(key, {})
                satellite_profiles[key] = _satellite_profile_override(
                    profile, shared_profile
                )
                overrides[self._selected_satellite] = satellite_profiles
                options[CONF_SATELLITE_OVERRIDES] = overrides
            else:
                options[CONF_PROFILES] = profiles
            return self.async_create_entry(title="", data=options)
        return self.async_show_form(
            step_id="edit_profile",
            data_schema=await _profile_schema(profiles.get(key, {}), self.hass, key,
                                         await _speaker_options(self.hass),
                                         require_default=(self._profile_scope == "global" and key == DEFAULT_PROFILE)),
            description_placeholders={"profile": key},
        )

    async def async_step_delete_profile(self, user_input=None):
        options = dict(self.config_entry.options)
        profiles = dict(self._profiles_for_scope())
        key = self._selected_profile_key
        if user_input is not None:
            if not user_input.get("confirm", False):
                return self.async_show_form(
                    step_id="delete_profile",
                    data_schema=vol.Schema({vol.Required("confirm", default=False): selector.BooleanSelector()}),
                    errors={"confirm": "confirmation_required"},
                )
            if self._profile_scope == "satellite":
                # Disable only this profile for this satellite. Keep all other
                # satellite overrides intact and leave shared profiles untouched.
                overrides = dict(options.get(CONF_SATELLITE_OVERRIDES, {}))
                satellite_profiles = dict(
                    overrides.get(self._selected_satellite, {})
                )
                satellite_profiles[key] = {"enabled": False}
                overrides[self._selected_satellite] = satellite_profiles
                options[CONF_SATELLITE_OVERRIDES] = overrides
            else:
                profiles.pop(key, None)
                options[CONF_PROFILES] = profiles
            return self.async_create_entry(title="", data=options)
        return self.async_show_form(
            step_id="delete_profile",
            data_schema=vol.Schema({vol.Required("confirm", default=False): selector.BooleanSelector()}),
        )

    async def async_step_satellite_profiles(self, user_input=None):
        if user_input is not None:
            self._selected_satellite = user_input["satellite_entity"]
            self._profile_scope = "satellite"
            return await self.async_step_profile_overview()
        return self.async_show_form(step_id="satellite_profiles", data_schema=vol.Schema({
            vol.Required("satellite_entity"): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="assist_satellite"))
        }))
