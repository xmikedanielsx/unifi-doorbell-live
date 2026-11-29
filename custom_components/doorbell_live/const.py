"""Constants for Doorbell Live."""

DOMAIN = "doorbell_live"
TITLE = "UniFi Protect Doorbell Live"

VERSION = "1.1.0"

EVENT_UNIFI_DOORBELL = "doorbell_live_unifi_doorbell"
EVENT_TALK_STATE = "doorbell_live_talk_state"

SERVICE_UNIFI_DOORBELL = "unifi_protect_doorbell"

CONF_MODE = "mode"
CONF_NAME = "name"
CONF_CAMERA_ENTITY = "camera_entity"
CONF_DASHBOARD_PATH = "dashboard_path"
CONF_EXTERNAL_BASE_URL = "external_base_url"
CONF_UNIFI_CONSOLE_URL = "unifi_console_url"
CONF_UNIFI_API_KEY = "unifi_api_key"
CONF_UNIFI_API_KEY_SECRET = "unifi_api_key_secret"
CONF_UNIFI_CAMERA_ID = "unifi_camera_id"
CONF_UNIFI_MODE = "unifi_mode"
CONF_TALKBACK_ENABLED = "talkback_enabled"
CONF_AUTO_OPEN_TARGETS = "auto_open_targets"
CONF_FFMPEG_PATH = "ffmpeg_path"
CONF_VERIFY_SSL = "verify_ssl"
CONF_DEFAULT_MUTED = "default_muted"
CONF_SHOW_METERS = "show_meters"

MODE_LOCAL = "local"
MODE_PROXIED = "proxied"
MODE_CLOUD = "cloud"
MODE_AUTO = "auto"
MODES = [MODE_LOCAL, MODE_PROXIED, MODE_CLOUD, MODE_AUTO]

UNIFI_MODE_SIMPLE = "simple"
UNIFI_MODE_STANDALONE = "standalone"
UNIFI_MODES = [UNIFI_MODE_SIMPLE, UNIFI_MODE_STANDALONE]
UNIFI_MODE_ALIASES = {
    "integration": UNIFI_MODE_SIMPLE,
    "ha": UNIFI_MODE_SIMPLE,
}

DEFAULT_MODE = MODE_AUTO
DEFAULT_UNIFI_MODE = UNIFI_MODE_SIMPLE
DEFAULT_NAME = TITLE
DEFAULT_DASHBOARD_PATH = "/dashboard-doorbell"
DEFAULT_TALKBACK_ENABLED = True
DEFAULT_VERIFY_SSL = True
DEFAULT_MUTED = True
DEFAULT_SHOW_METERS = True

DATA_MANAGER = "manager"
DATA_CLIENTS = "clients"
DATA_UNSUBSCRIBERS = "unsubscribers"

WS_CONFIG = "doorbell_live/config"
WS_REGISTER_CLIENT = "doorbell_live/register_client"
WS_LIST_CLIENTS = "doorbell_live/list_clients"
WS_TALK_START = "doorbell_live/talk_start"
WS_TALK_CHUNK = "doorbell_live/talk_chunk"
WS_TALK_STOP = "doorbell_live/talk_stop"

SECRET_PREFIX = "!secret "
