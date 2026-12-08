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


VOICE_SEPARATOR = "::"
VOICE_DEFAULT = "__default_voice__"


def _engine_voice_options(hass) -> list[dict[str, str]]:
    """Use the proven per-engine voice discovery and label each choice."""
    choices = []
    for engine_id in hass.states.async_entity_ids("tts"):
        if engine_id == "tts.speaker_id_router":
            continue
        state = hass.states.get(engine_id)
        engine_name = state.attributes.get("friendly_name", engine_id) if state else engine_id
        for voice in _voice_options(hass, engine_id):
            choices.append({"value": f"{engine_id}{VOICE_SEPARATOR}{voice['value']}",
                            "label": f"{engine_name} — {voice['label']}"})
    return sorted(choices, key=lambda item: (item["label"].casefold(), item["value"]))


def _optional(name, value=None):
    return vol.Optional(name, default=value) if value is not None and value != "" else vol.Optional(name)


def _profile_schema(profile, hass, key, speakers, require_default=False):
    """All fields are visible on the first visit, including for a new profile."""
    fields = {}
    if key != DEFAULT_PROFILE:
        speaker = profile.get("speaker_id", "")
        choices = list(speakers)
        if speaker and all(item["value"] != speaker for item in choices):
            choices.append({"value": speaker, "label": f"Saved Speaker ID — {speaker}"})
        if choices:
            fields[_optional("speaker_id", speaker)] = selector.SelectSelector(selector.SelectSelectorConfig(
                options=choices, mode=selector.SelectSelectorMode.DROPDOWN))
            fields[vol.Optional("speaker_id_manual")] = selector.TextSelector()
        else:
            fields[_optional("speaker_id", speaker)] = selector.TextSelector()
    fields[_optional("name", profile.get("name"))] = selector.TextSelector()
    for field, domain in (("agent", "conversation"), ("tts_engine", "tts")):
        value = profile.get(field)
        marker = (vol.Required(field, default=value) if value else vol.Required(field)) if require_default else _optional(field, value)
        fields[marker] = selector.EntitySelector(selector.EntitySelectorConfig(domain=domain))
    engine = profile.get("tts_engine", "")
    voice = profile.get("tts_voice", "")
    choices = [{"value": VOICE_DEFAULT, "label": "Default / inherited voice"}, *_engine_voice_options(hass)]
    current = f"{engine}{VOICE_SEPARATOR}{voice}" if engine and voice else VOICE_DEFAULT
    if all(item["value"] != current for item in choices):
        choices.append({"value": current, "label": f"{engine} — Saved voice: {voice}"})
    fields[vol.Optional("tts_voice_choice", default=current)] = selector.SelectSelector(selector.SelectSelectorConfig(
        options=choices, mode=selector.SelectSelectorMode.DROPDOWN))
    # Some engines do not enumerate voices. A manual ID must remain possible,
    # even when another engine has enumerated voices.
    fields[_optional("tts_voice_manual", voice if voice and not engine else None)] = selector.TextSelector()
    return vol.Schema(fields)


class ProfileError(ValueError):
    """A validation failure with a translatable field-specific error."""
    def __init__(self, field, code):
        self.field = field
        self.code = code
        super().__init__(code)


def _clean_profile_input(user_input, existing, key, require_default=False):
    """Adapt single-profile input to the original 0.2.10 storage normalizer."""
    old = dict(existing or {})
    speaker = (user_input.get("speaker_id_manual") or user_input.get("speaker_id", old.get("speaker_id", "")) or "").strip().casefold()
    agent = user_input.get("agent", old.get("agent", "")) or ""
    engine = user_input.get("tts_engine", old.get("tts_engine", "")) or ""
    if key != DEFAULT_PROFILE and not speaker:
        raise ProfileError("speaker_id", "speaker_required")
    if require_default and not agent:
        raise ProfileError("agent", "agent_required")
    if require_default and not engine:
        raise ProfileError("tts_engine", "engine_required")
    if agent == "conversation.speaker_id_router":
        raise ProfileError("agent", "router_not_allowed")
    if engine == "tts.speaker_id_router":
        raise ProfileError("tts_engine", "router_not_allowed")
    manual_voice = (user_input.get("tts_voice_manual") or "").strip()
    choice = user_input.get("tts_voice_choice")
    if manual_voice:
        voice = manual_voice
    elif choice == VOICE_DEFAULT:
        voice = ""
    elif choice:
        chosen_engine, separator, voice = choice.partition(VOICE_SEPARATOR)
        if not separator or not voice or chosen_engine != engine:
            raise ProfileError("tts_voice_choice", "voice_engine_mismatch")
    else:
        voice = old.get("tts_voice", "") if engine == old.get("tts_engine", "") else ""
    if voice and not engine:
        raise ProfileError("tts_engine", "engine_required")
    values = {f"{key}_enabled": True,
              f"{key}_name": user_input.get("name", old.get("name", "")) or "",
              f"{key}_speaker_id": speaker, f"{key}_agent": agent,
              f"{key}_tts_engine": engine, f"{key}_tts_voice": voice}
    return _profiles_from_input(values, {key: old})[key]


def _merged_profiles(shared, overrides):
    """Match 0.2.10 runtime semantics, including explicit False and blank inheritance."""
    result = {key: dict(profile) for key, profile in shared.items()}
    for key, override in overrides.items():
        profile = result.setdefault(key, {})
        profile.update({field: value for field, value in override.items() if value is not None and value != ""})
    return result


def _active(key, profile):
    return key == DEFAULT_PROFILE or bool(profile) and bool(profile.get("enabled", True))


def _available_profile_key(profiles):
    # Prefer unused slots. A disabled profile remains selectable and recoverable.
    for key in PROFILE_KEYS[1:]:
        if key not in profiles or not profiles[key]:
            return key
    return next((key for key in PROFILE_KEYS[1:] if not _active(key, profiles.get(key, {}))), None)


def _validate_duplicate(profiles, key, profile):
    speaker = (profile.get("speaker_id") or "").strip().casefold()
    if speaker and any(other != key and other != DEFAULT_PROFILE and _active(other, value)
                       and (value.get("speaker_id") or "").strip().casefold() == speaker
                       for other, value in profiles.items()):
        raise ProfileError("speaker_id", "duplicate_speaker")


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


class SpeakerIDRouterConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 2

    async def async_step_user(self, user_input=None):
        errors = {}
        initial = {"name": "Default"}
        if user_input is not None:
            try:
                profile = _clean_profile_input(user_input, initial, DEFAULT_PROFILE, True)
            except ProfileError as err:
                errors[err.field] = err.code
            else:
                await self.async_set_unique_id(DOMAIN)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title="Assist Speaker ID Router",
                    data={},
                    options={
                        CONF_MODE: MODE_SHARED,
                        CONF_PROFILES: {DEFAULT_PROFILE: profile},
                        CONF_SATELLITE_OVERRIDES: {},
                    },
                )
        schema = _profile_schema(initial, self.hass, DEFAULT_PROFILE, [], True)
        if user_input is not None:
            schema = self.add_suggested_values_to_schema(schema, user_input)
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    @staticmethod
    def async_get_options_flow(config_entry):
        return SpeakerIDRouterOptionsFlow()


class SpeakerIDRouterOptionsFlow(config_entries.OptionsFlowWithReload):

    async def async_step_init(self, user_input=None):
        default = self.config_entry.options.get(CONF_PROFILES, {}).get(DEFAULT_PROFILE, {})
        if (not default.get("agent") or not default.get("tts_engine")
                or default.get("agent") == "conversation.speaker_id_router"
                or default.get("tts_engine") == "tts.speaker_id_router"):
            self._profile_scope = "global"
            self._selected_profile_key = DEFAULT_PROFILE
            self._adding_profile = False
            return await self.async_step_edit_profile()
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

    def _local_profiles(self):
        options = self.config_entry.options
        if self._profile_scope == "satellite":
            return options.get(CONF_SATELLITE_OVERRIDES, {}).get(self._selected_satellite, {})
        return options.get(CONF_PROFILES, {})

    def _profiles_for_scope(self):
        local = self._local_profiles()
        if self._profile_scope == "satellite":
            return _merged_profiles(self.config_entry.options.get(CONF_PROFILES, {}), local)
        return local

    def _save_profile(self, key, profile):
        """Replace only the selected slot with a complete 0.2.10-style profile."""
        options = dict(self.config_entry.options)
        local = dict(self._local_profiles())
        if profile is None:
            local.pop(key, None)
        else:
            local[key] = profile
        if self._profile_scope == "satellite":
            overrides = dict(options.get(CONF_SATELLITE_OVERRIDES, {}))
            if local:
                overrides[self._selected_satellite] = local
            else:
                overrides.pop(self._selected_satellite, None)
            options[CONF_SATELLITE_OVERRIDES] = overrides
        else:
            options[CONF_PROFILES] = local
        return self.async_create_entry(title="", data=options)

    async def async_step_global_profiles(self, user_input=None):
        self._profile_scope = "global"
        return await self.async_step_profile_overview()

    async def async_step_profile_overview(self, user_input=None):
        menu = {"select_profile": "Edit or disable a profile"}
        if _available_profile_key(self._profiles_for_scope()) is not None:
            menu["add_profile"] = "Add profile"
        return self.async_show_menu(step_id="profile_overview", menu_options=menu)

    async def async_step_select_profile(self, user_input=None):
        if user_input is not None:
            self._selected_profile_key = user_input["profile"]
            self._adding_profile = False
            return await self.async_step_profile_action()
        profiles = self._profiles_for_scope()
        local = self._local_profiles()
        choices = []
        for key in PROFILE_KEYS:
            profile = profiles.get(key, {})
            if key != DEFAULT_PROFILE and key not in profiles:
                continue
            label = profile.get("name") or ("Default" if key == DEFAULT_PROFILE else key.upper())
            if profile.get("speaker_id") and key != DEFAULT_PROFILE:
                label += f" ({profile['speaker_id']})"
            if not _active(key, profile):
                label += " — disabled"
            if self._profile_scope == "satellite":
                label += " — local" if key in local else " — shared"
            choices.append({"value": key, "label": label})
        return self.async_show_form(step_id="select_profile", data_schema=vol.Schema({
            vol.Required("profile"): selector.SelectSelector(selector.SelectSelectorConfig(
                options=choices, mode=selector.SelectSelectorMode.DROPDOWN))
        }))

    async def async_step_profile_action(self, user_input=None):
        key = self._selected_profile_key
        menu = {"edit_profile": "Edit / enable profile"}
        if key != DEFAULT_PROFILE:
            menu["delete_profile"] = "Disable profile"
        if self._profile_scope == "satellite" and key in self._local_profiles():
            menu["inherit_profile"] = "Restore shared profile"
        return self.async_show_menu(step_id="profile_action", menu_options=menu)

    async def async_step_add_profile(self, user_input=None):
        key = _available_profile_key(self._profiles_for_scope())
        if key is None:
            return self.async_abort(reason="no_profile_slots")
        self._selected_profile_key = key
        # A reused slot must not silently inherit the previous speaker's data.
        self._adding_profile = True
        return await self.async_step_edit_profile()

    async def async_step_edit_profile(self, user_input=None):
        key = self._selected_profile_key
        profiles = self._profiles_for_scope()
        existing = {} if getattr(self, "_adding_profile", False) else profiles.get(key, {})
        require_default = self._profile_scope == "global" and key == DEFAULT_PROFILE
        errors = {}
        if user_input is not None:
            try:
                profile = _clean_profile_input(user_input, existing, key, require_default)
                if self._profile_scope == "satellite":
                    # Do not let an omitted field change the effective speaker ID
                    # or voice via the runtime's blank-value inheritance rule.
                    shared = self.config_entry.options.get(CONF_PROFILES, {})
                    effective = _merged_profiles(shared, {key: profile})[key]
                    if (profile.get("tts_engine") and effective.get("tts_voice")
                            and not profile.get("tts_voice")
                            and effective.get("tts_engine") != shared.get(key, {}).get("tts_engine")):
                        raise ProfileError("tts_voice_choice", "inherited_voice_mismatch")
                else:
                    effective = profile
                _validate_duplicate(profiles, key, effective)
            except ProfileError as err:
                errors[err.field] = err.code
            else:
                return self._save_profile(key, profile)
        schema = _profile_schema(existing, self.hass, key, await _speaker_options(self.hass), require_default)
        if user_input is not None:
            schema = self.add_suggested_values_to_schema(schema, user_input)
        return self.async_show_form(step_id="edit_profile", data_schema=schema, errors=errors)

    async def async_step_delete_profile(self, user_input=None):
        key = self._selected_profile_key
        if key == DEFAULT_PROFILE:
            return self.async_abort(reason="default_required")
        if user_input and user_input.get("confirm"):
            profile = dict(self._local_profiles().get(key, self._profiles_for_scope().get(key, {})))
            profile["enabled"] = False
            return self._save_profile(key, profile)
        return self.async_show_form(step_id="delete_profile",
            data_schema=vol.Schema({vol.Required("confirm", default=False): selector.BooleanSelector()}),
            errors={"confirm": "confirmation_required"} if user_input is not None else {})

    async def async_step_inherit_profile(self, user_input=None):
        if self._profile_scope != "satellite":
            return self.async_abort(reason="satellite_required")
        if user_input and user_input.get("confirm"):
            return self._save_profile(self._selected_profile_key, None)
        return self.async_show_form(step_id="inherit_profile",
            data_schema=vol.Schema({vol.Required("confirm", default=False): selector.BooleanSelector()}),
            errors={"confirm": "confirmation_required"} if user_input is not None else {})

    async def async_step_satellite_profiles(self, user_input=None):
        if user_input is not None:
            self._selected_satellite = user_input["satellite_entity"]
            self._profile_scope = "satellite"
            return await self.async_step_profile_overview()
        return self.async_show_form(step_id="satellite_profiles", data_schema=vol.Schema({
            vol.Required("satellite_entity"): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="assist_satellite"))
        }))
