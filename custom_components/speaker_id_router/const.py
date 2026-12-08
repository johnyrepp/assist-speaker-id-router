DOMAIN = "speaker_id_router"
CONF_PROFILES = "profiles"
CONF_MODE = "mode"
CONF_SATELLITE_OVERRIDES = "satellite_overrides"
MODE_SHARED = "shared"
MODE_PER_SATELLITE = "per_satellite"
PROFILE_KEYS = ("default", "p1", "p2", "p3", "p4", "p5")
DEFAULT_PROFILE = "default"
ROUTED_CONVERSATION_PREFIX = "sidrouter|"

# Invisible separator + zero-width bit alphabet + invisible separator.
# This survives HA's normal speech string hand-off without adding visible text.
MARKER_START = "\u2063"
MARKER_END = "\u2063"
BIT_ZERO = "\u200b"
BIT_ONE = "\u200c"
