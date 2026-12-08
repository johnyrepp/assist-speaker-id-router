# Assist Speaker ID Router

<p align="center">
  <img src="icon.png" alt="Assist Speaker ID Router" width="160">
</p>

[English](README.md) | [Česky](README.cs.md)

<!-- ha-marketplace:exclude-start -->

**Quick installation and setup:**

[![Open repository in Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=johnyrepp&repository=assist-speaker-id-router&category=integration)

[![Add integration to Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=speaker_id_router)

The first button opens the repository in Marketplace. Use the second after installing the integration and restarting Home Assistant if required.

<!-- ha-marketplace:exclude-end -->

**Automatically select a Home Assistant Assist conversation agent, TTS engine and voice based on who is speaking.**

Assist Speaker ID Router is a custom integration for Home Assistant that complements [Assist Speaker ID](https://github.com/witold-gren/home-assistant-assist-speaker-id). It uses the speaker identity from the current voice request to route the conversation to a configured agent and the response to the appropriate speech synthesis provider. It does not replace speaker recognition or the conversation agent itself.

## Features

- Individual conversation agents, TTS engines and voices for different speakers.
- A required default profile for unknown or unconfigured speakers.
- Up to five speaker profiles in addition to the default profile, shared across satellites or customized for individual satellites.
- Automatic discovery of enrolled speakers through `speaker_id.list_speakers`, with manual ID entry as a fallback.
- Voice selection across available TTS engines, with validation of the selected engine and voice.
- Create, edit and enable a profile in a single form; disable profiles or restore shared satellite settings without removing the integration.

## Requirements

- Home Assistant with support for custom integrations.
- [Assist Speaker ID](https://github.com/witold-gren/home-assistant-assist-speaker-id) installed, configured and working, with the desired speakers enrolled.
- At least one configured conversation agent and one TTS engine other than Speaker ID Router.
- The built-in [Home Assistant Marketplace](https://www.home-assistant.io/integrations/marketplace/) (Home Assistant 2026.11 or later) is recommended. Manual installation is also supported.

[HA MCP Assist](https://github.com/Moballo-LLC/ha-mcp-assist) is optional. Its conversation profiles can be used as routing targets, just like other compatible Home Assistant conversation agents.

## Installation

### Option A — Marketplace (recommended)

1. Open **Settings → Marketplace** in Home Assistant.
2. Select **Add from link** and enter `https://github.com/johnyrepp/assist-speaker-id-router`.
3. Connect your GitHub account if prompted. Select **Add**; if a content type is requested, choose **Integration**.
4. Open **Assist Speaker ID Router** in the Marketplace and select **Install**. Confirm the selected version.
5. Restart Home Assistant if requested. If setup does not open automatically, continue with [Initial setup](#initial-setup).

Home Assistant 2026.11 and later include Marketplace; no separate HACS installation is needed. Earlier versions use HACS, where the repository can be added under **Custom repositories → Integration**. Compatibility with earlier Home Assistant versions is not guaranteed.

### Option B — Manual installation

1. Download the source ZIP of the desired version from [Releases](https://github.com/johnyrepp/assist-speaker-id-router/releases). To test the development version, use **Code → Download ZIP** in the repository instead.
2. Extract the archive and copy its `custom_components/speaker_id_router` folder into your Home Assistant configuration directory's `custom_components` folder.
3. Verify that the manifest is located at `/config/custom_components/speaker_id_router/manifest.json`, with no additional nested repository directory.
4. Restart Home Assistant.
5. Continue with [Initial setup](#initial-setup).

Use either Marketplace (HACS on older versions) or manual installation consistently to avoid overwriting the same files.

## Initial setup

1. Open **Settings → Devices & services → Add integration**.
2. Search for **Assist Speaker ID Router**.
3. Configure the required **Default** profile:
   - **Profile name:** a descriptive name (optional).
   - **Conversation agent:** the actual assistant to use as the fallback.
   - **TTS engine:** the actual speech synthesis provider.
   - **TTS voice:** select a voice belonging to that engine, or use its default voice.
4. Submit the form to create the integration.

> **Important:** The default profile must have a conversation agent and a TTS engine. Never select Speaker ID Router itself as a target inside a profile. The default profile cannot be disabled.

The integration starts in shared-profile mode. If an existing installation is missing its default agent or TTS engine, opening **Configure** takes you directly to the default-profile editor.

## Managing profiles

Open **Settings → Devices & services → Assist Speaker ID Router → Configure**.

### Add a speaker profile

1. Select **Shared voice profiles → Add profile**.
2. Select the enrolled speaker or enter the exact Speaker ID manually.
3. Enter a profile name, select the conversation agent and TTS engine, and choose a matching voice.
4. Save the profile. All fields are configured together.

The display name is only a label; matching uses the actual Speaker ID. The same Speaker ID cannot be assigned to multiple active profiles within the same profile set. If an agent or TTS engine is not specified for a speaker profile, the router can use the default profile's corresponding setting.

| Field | Purpose |
| --- | --- |
| Speaker ID | Identity reported by Assist Speaker ID. |
| Profile name | Human-readable label. |
| Conversation agent | Assistant that handles the request. |
| TTS engine | Speech synthesis provider. |
| TTS voice | Voice of the selected provider. |
| Manual Speaker ID (optional) | Exact speaker ID; overrides the speaker dropdown when filled in. |
| Manual TTS voice ID (optional) | Exact provider-specific voice ID; overrides the voice dropdown when filled in. |

Leave manual fields empty when the desired values are available in the dropdowns. Voices are labelled with their corresponding engine. Available voices depend on the provider and its supported languages; a provider that does not support a custom voice option may ignore the configured voice.

### Edit or disable a profile

Choose **Shared voice profiles → Edit or disable a profile**, select the profile, then choose **Edit / enable profile** or **Disable profile**. Disabling keeps its saved settings and requires confirmation. A disabled profile can be re-enabled by editing it; if all slots are occupied, adding a new profile may reuse a disabled slot.

### Shared or per-satellite profiles

In **Configure → Satellite mode**, choose one of the following:

- **Shared profiles for all satellites:** all voice satellites use the shared profiles.
- **Separate profiles for each satellite:** shared profiles are the baseline, and individual satellites can override them.

In per-satellite mode, open **Per-satellite voice profiles**, select the satellite and manage its profiles. Choose **Restore shared profile** on a local override to remove that override without changing the shared settings. Unmodified satellites continue using the shared profiles.

## Configure Home Assistant Assist

Open **Settings → Voice assistants**, edit the assistant used by your voice satellite and set:

| Pipeline component | Selection |
| --- | --- |
| Speech-to-text (STT) | **Speech to text with speaker** (provided by Assist Speaker ID) |
| Conversation agent | **Speaker ID Router** |
| Text-to-speech (TTS) | **Speaker ID Router** |

The integration is listed as **Assist Speaker ID Router**, while its conversation and TTS entities are named **Speaker ID Router**.

> To route both conversations and voices, select the router as both conversation agent and TTS engine. Selecting another TTS engine directly in the pipeline bypasses speaker-specific TTS routing.

Ensure the configured voice assistant is assigned to the satellite you are testing.

### Example

| Recognized speaker | Conversation agent | TTS voice |
| --- | --- | --- |
| Speaker A | Assistant A | Voice A |
| Speaker B | Assistant B | Voice B |
| Unknown speaker | Default assistant | Default voice |

Assist Speaker ID identifies the speaker; the router selects the profile and forwards the request to the selected conversation agent. Its TTS component then uses the corresponding engine and voice. The selected agent retains its own model, provider, prompts and tools.

## Updating

- **Marketplace:** open **Settings → Updates** and install the available integration update. Restart Home Assistant afterwards.
- To receive pre-releases, enable the repository's **Pre-release** entity on its device page under **Settings → Devices & services → Marketplace**, then turn on the switch. On the repository page, **Install another version** allows choosing an available version. Restore a backup if you need to roll back an update.
- **Older Home Assistant with HACS:** use the HACS update interface, then restart.
- **Manual:** back up your installation, replace the integration folder with the new version and restart Home Assistant.

An ordinary update does not require deleting the integration or recreating profiles. Version 0.2.11 preserves the profile storage format used by 0.2.10. After updating, check the default profile, satellite mode and routing with a real voice request.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Speaker is missing from the selector | Confirm enrollment and availability of `speaker_id.list_speakers`; use the exact manual Speaker ID if needed. |
| Default assistant is always used | Verify the pipeline's STT and conversation agent, exact Speaker ID, active profile and any satellite override. |
| Assistant or TTS engine is not configured | Open Configure and complete the default profile; verify the selected target integrations are available. |
| Agent changes but voice does not | Select Speaker ID Router as pipeline TTS, check the profile's engine and matching voice, and ensure the provider supports custom voice selection. |
| A satellite uses an unexpected profile | Check the assigned voice assistant, satellite mode and local overrides. Restore shared settings if appropriate. |

For additional diagnostics, enable debug logging for Assist Speaker ID Router, reproduce the problem and inspect the Home Assistant Core log for `SID-DIAG` or `speaker_id_router`. Disable debug logging afterwards.

## Compatibility and security

The project has been tested with Home Assistant Core 2026.12.0, Assist Speaker ID 0.4.0 and optional HA MCP Assist 1.22.0. Live testing covered router 0.2.10 and the 0.2.11 beta; the final 0.2.11 changes also include offline regression checks. This is a tested configuration, not a minimum-version guarantee.

Speaker recognition is not a security or authentication mechanism. Configure appropriate access restrictions for the target agents and expose only the entities they need. The handling of voice data and AI requests depends on Assist Speaker ID and the selected providers.

## Related projects and support

- [Assist Speaker ID](https://github.com/witold-gren/home-assistant-assist-speaker-id) — speaker recognition.
- [HA MCP Assist](https://github.com/Moballo-LLC/ha-mcp-assist) — optional MCP-powered conversation agent with configurable AI profiles and tools.

This is an independent companion project, not an official part of Home Assistant or the projects above.

Report bugs or request features via [GitHub Issues](https://github.com/johnyrepp/assist-speaker-id-router/issues). Include the relevant versions, expected and actual behavior, and sanitized logs where appropriate. Never share access tokens, API keys or other credentials.
