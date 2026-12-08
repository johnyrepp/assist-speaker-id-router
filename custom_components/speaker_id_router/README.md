# Assist Speaker ID Router 0.2.10

Experimental Home Assistant custom integration for per-speaker conversation agents and TTS voices.

## Entities

- `conversation.speaker_id_router` selects a configured conversation agent using the current request's Assist Speaker ID result.
- `tts.speaker_id_router` reads an invisible marker attached to that response and delegates synthesis to the configured TTS entity and voice.

The conversation entity keeps the original unique ID from 0.1.1, so an existing Assist pipeline selection should remain intact after upgrade. The new TTS entity is `tts.speaker_id_router`.

## Profiles

The integration supports five user profiles (`p1`–`p5`) plus a required default profile for unknown speakers. Each profile contains:

- Display name
- Speaker ID (the ID reported by Assist Speaker ID, e.g. `pepa`)
- Conversation agent entity
- TTS engine entity
- Optional TTS voice

The profile editor displays the conversation agent, TTS engine and TTS voice together on one screen. Voice choices are collected from the currently available TTS entities and labelled with their provider. Home Assistant's standard config-flow form cannot dynamically filter the voice dropdown immediately when another field changes, so choose a voice belonging to the selected provider.

## Satellite modes

- **Shared**: all satellites use the global profile set.
- **Per satellite**: add a profile set for each `assist_satellite` entity. Satellites without an override fall back to the global profiles.

You can switch modes at any time. Existing overrides are retained when switching back to shared mode.

## Upgrade from 0.1.1

1. Back up `/config/custom_components/speaker_id_router`.
2. Replace the folder with this release's `custom_components/speaker_id_router` folder.
3. Restart Home Assistant. Configure your own speaker IDs, conversation agents, TTS engines and voices; no personal profiles or provider choices are preconfigured.
4. Open **Settings → Devices & services → Assist Speaker ID Router → Configure** and set the agent, TTS engine and TTS voice for each active profile in the same form.
5. In the Assist pipeline used by each Voice PE, keep the Speaker ID STT provider and select `Assist Speaker ID Router` as both the conversation agent and TTS engine. This is required: if the pipeline still points directly to Edge TTS or Google TTS, the profile-specific TTS routing is bypassed.

## Technical notes

- Speaker identification uses `custom_components.speaker_id.api.get_speaker(hass)`, the API documented by Assist Speaker ID.
- Conversation IDs are namespaced by target agent and satellite so MCP Assist profiles keep separate histories.
- A private-use-free, zero-width Unicode marker carries the selected profile and satellite key through Home Assistant's non-streaming response-to-TTS hand-off. The TTS proxy removes it before sending text to the provider. It may remain invisibly in the outer Assist transcript.
- Streaming is intentionally disabled for the Router entities. This is necessary because the response marker must be present before the TTS engine receives the complete text.
- The TTS proxy delegates to the selected engine's internal audio method and applies its default options plus the configured `voice` option. Provider-specific options beyond `voice` use the selected engine's defaults.
- This release has been syntax-checked and exercised with mocked TTS/conversation entities. It has not been installed in a live Home Assistant instance; validate the first run in logs before relying on it.


### Automatic speaker selection

When Assist Speaker ID is installed and loaded, the profile form reads enrolled speakers through the public `speaker_id.list_speakers` Home Assistant service. Select the speaker by its displayed name; the integration stores its speaker ID. If the service is unavailable, manual ID entry remains as a fallback. Reopen the profile form to refresh the list after enrolling a new speaker.
