# Assist Speaker ID Router

<p align="center">
  <img src="icon.png" alt="Assist Speaker ID Router" width="160">
</p>

**Route Home Assistant Assist conversations and text-to-speech voices according to the person speaking.**

Assist Speaker ID Router is a companion custom integration for [Assist Speaker ID](https://github.com/witold-gren/home-assistant-assist-speaker-id). It uses the speaker identity detected by Assist Speaker ID to select the appropriate Home Assistant conversation agent and, optionally, the TTS engine and voice.

It extends the original speaker-recognition integration. It does **not** replace it.

[English](README.md) | [Česky](README.cs.md)

## Features

- Selects a conversation agent based on the identified speaker.
- Allows a separate TTS engine and voice to be configured for each speaker profile.
- Uses a configurable default profile when the speaker is unknown or has no matching profile.
- Supports shared profile configuration across all voice satellites or separate configuration for individual satellites.
- Automatically retrieves enrolled speakers through the `speaker_id.list_speakers` service when available.
- Provides manual Speaker ID entry if automatic speaker discovery is unavailable.
- Allows multiple conversation agents to be used without changing their individual configuration.

The selected conversation agent remains responsible for its own AI provider, model, system prompt, tools and conversation configuration. The Router selects the configured agent; it does not replace the agent's internal settings.

## How it works

The integrations have separate responsibilities:

1. **Assist Speaker ID** identifies the person speaking and makes the speaker information available to the current Assist pipeline request.
2. **Assist Speaker ID Router** uses that identity to select the configured conversation agent and TTS settings.
3. **The selected conversation agent** processes the request and generates the response.
4. **The Router's TTS component** selects the configured speech engine and voice for the response.

## Required Home Assistant voice pipeline configuration

For speaker-based conversation and TTS routing, configure the Home Assistant voice pipeline as follows:

1. **Speech-to-text:** select **Speech to text with speaker**, provided by Assist Speaker ID.
2. **Conversation agent:** select **Assist Speaker ID Router**.
3. **Text-to-speech:** select **Assist Speaker ID Router** as well, if you want the Router to select the TTS engine and voice according to the speaker profile.

> **Important:** Selecting Assist Speaker ID Router only as the conversation agent is not sufficient for speaker-based TTS routing. The Router must also be selected as the pipeline's TTS engine. If another TTS integration is selected directly, that integration handles speech output instead.

## Configuration

After installing the integration:

1. Open **Settings → Devices & services**.
2. Select **Add integration**.
3. Search for **Assist Speaker ID Router**.
4. Complete the configuration flow by setting the required default conversation agent and TTS engine.
5. Choose whether profiles should be shared across all satellites or configured separately for individual satellites.
6. Open **Configure → Shared voice profiles** to manage profiles.
7. Enable and configure the speaker profiles you need.
8. For each active profile, select the speaker identity, conversation agent, TTS engine and TTS voice.
9. Save the configuration.
10. Select Assist Speaker ID Router in the Home Assistant voice pipeline as described above.

### Recommended default profile

The default profile is used whenever the speaker is unknown or no configured profile matches the detected speaker.

Configure all three settings deliberately:

- **Conversation agent:** the assistant that should answer when the speaker cannot be identified or has no dedicated profile.
- **TTS engine:** the speech service to use for the default profile.
- **TTS voice:** the voice to use with that engine.

The default profile cannot be disabled and must point to a valid conversation agent and a working TTS configuration. This ensures predictable behavior when speaker recognition cannot identify a person.

### Configuring the default assistant profile

The following screenshots show the default assistant profile configuration:

<p align="center">
  <img src="docs/images/default_assist.png"
       alt="Default assistant profile configuration"
       width="800">
</p>

<p align="center">
  <img src="docs/images/default_assist1.png"
       alt="Default assistant profile configuration – additional settings"
       width="800">
</p>

> **Configuration note:** All fields of a profile are edited together and saved once. The screenshots above show the older editor. Choose a voice labelled with the selected engine, or enter its exact ID manually. Disabled profiles can be edited and re-enabled; satellite overrides can be reset to the shared profile.

### Speaker profiles

Each active profile connects a speaker identity with:

- a conversation agent;
- a TTS engine;
- a TTS voice.

The configured Speaker ID must match the identity reported by Assist Speaker ID. The display name is only a human-readable label.

### Shared and satellite-specific configuration

The integration supports two configuration modes:

- **Shared profiles:** the same speaker-to-agent and TTS assignments are used by all voice satellites.
- **Satellite-specific profiles:** each satellite can have its own profile assignments.

Use satellite-specific configuration when different rooms or devices should use different assistants, voices or speaker mappings.

## Recommended companion integration: HA MCP Assist

Assist Speaker ID Router works with compatible Home Assistant conversation agents. **HA MCP Assist is optional**, but it is a useful companion for building more capable AI voice assistants.

[HA MCP Assist](https://github.com/Moballo-LLC/ha-mcp-assist) is a separate Home Assistant conversation integration that exposes Home Assistant capabilities to AI models through the **Model Context Protocol (MCP)**.

Instead of sending every exposed entity and state to the AI model in every prompt, MCP Assist allows the model to discover relevant areas, devices and entities when needed. This helps keep prompts smaller and makes larger Home Assistant installations easier to work with.

Depending on the enabled tools and configuration, HA MCP Assist can:

- discover areas, devices and exposed entities;
- retrieve current entity states and details;
- control exposed Home Assistant entities;
- run scripts and automations;
- access Recorder history;
- retrieve calendar and weather information;
- use optional tools such as web search, URL reading and unit conversion;
- work with Music Assistant;
- use multiple conversation profiles with different provider and model settings;
- use optional memory tools for user-approved notes and information.

It supports a range of local and cloud model providers. The actual capabilities depend on the selected model and enabled MCP tool families. Models with reliable tool/function-calling support are recommended.

### Why use both integrations?

They complement each other:

- **Assist Speaker ID** answers: *Who is speaking?*
- **Assist Speaker ID Router** answers: *Which assistant and voice should handle this person?*
- **HA MCP Assist** provides the AI conversation profiles and tools for interacting with Home Assistant.

For example, different household members can be routed to different HA MCP Assist profiles. Each profile can have its own provider, model and prompt configuration.

HA MCP Assist is not required by Assist Speaker ID Router. You can use other compatible Home Assistant conversation agents instead.

## Tested configuration

The following combination was used for the project's testing:

| Component                | Tested version |
| ------------------------ | -------------: |
| Home Assistant Core      |    `2026.12.0` |
| Assist Speaker ID        |        `0.4.0` |
| HA MCP Assist            |       `1.22.0` |
| Assist Speaker ID Router |       `0.2.10` |

This table documents the versions used during testing. It does not imply that every combination of older or newer versions has been tested. Compatibility may change as Home Assistant and the companion integrations evolve.

## Requirements

- Home Assistant with support for custom integrations and config flows.
- [Assist Speaker ID](https://github.com/witold-gren/home-assistant-assist-speaker-id), installed and configured, for speaker recognition.
- At least one compatible Home Assistant conversation agent.
- A configured TTS integration if speaker-specific speech output is required.

HA MCP Assist is optional.

## Installation via HACS

1. Open HACS.
2. Open the HACS menu and select **Custom repositories**.
3. Add this repository:

   `https://github.com/johnyrepp/assist-speaker-id-router`

4. Select **Integration** as the category.
5. Add the repository.
6. Find **Assist Speaker ID Router** and install it.
7. Restart Home Assistant.
8. Go to **Settings → Devices & services → Add integration**.
9. Search for **Assist Speaker ID Router** and complete the setup.

## Troubleshooting

### Speakers are missing from the profile selector

- Make sure Assist Speaker ID is installed and working.
- Check whether the `speaker_id.list_speakers` service is available.
- If automatic discovery is unavailable, enter the Speaker ID manually.

### The conversation agent changes, but the TTS voice does not

- Make sure Assist Speaker ID Router is selected as the pipeline's TTS engine as well as its conversation agent.
- Check that the profile has a TTS engine and voice selected.
- Make sure the selected TTS integration is installed and configured.

### An unknown speaker gets the wrong assistant or voice

- Check the default profile.
- Verify its conversation agent, TTS engine and voice.
- Make sure each configured Speaker ID matches the identity reported by Assist Speaker ID.

### A satellite uses an unexpected profile

- Check whether shared or satellite-specific configuration is selected.
- In satellite-specific mode, review the profile assignments for the satellite handling the request.

### A profile keeps using the default assistant

- Check the exact Speaker ID, not only the profile display name.
- In satellite mode, check whether a local profile is disabled or overrides the shared profile.
- Use **Restore shared profile** to remove only that satellite override.
- Version 0.2.11 preserves the routing behavior and storage format of 0.2.10. Existing configurations missing a default agent or TTS engine open the default-profile editor first. Run `python check_router_regression.py` for offline regression checks.

## Privacy and security

Speaker recognition and AI processing may involve voice data, Home Assistant entity states and external AI providers.

Only expose the Home Assistant entities that the assistant should be allowed to access. Review the privacy and security documentation of Assist Speaker ID, HA MCP Assist and your chosen AI provider.

Never include API keys, access tokens or other private credentials in screenshots, logs or issue reports.

## Related projects

- [Assist Speaker ID](https://github.com/witold-gren/home-assistant-assist-speaker-id) — local speaker recognition for Home Assistant Assist.
- [HA MCP Assist](https://github.com/Moballo-LLC/ha-mcp-assist) — optional MCP-powered Home Assistant conversation agent.

Assist Speaker ID Router is an independent companion project. It is not an official part of either project.

## Support

For bug reports and feature requests, please open an issue in the [Assist Speaker ID Router repository](https://github.com/johnyrepp/assist-speaker-id-router/issues).
