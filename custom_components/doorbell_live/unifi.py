"""UniFi Protect integration API helpers."""

from __future__ import annotations

from dataclasses import dataclass
import logging

from aiohttp import ClientError, ClientTimeout
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

_LOGGER = logging.getLogger(__name__)


class UniFiTalkbackError(Exception):
    """Raised when a UniFi talkback session cannot be created."""


@dataclass(slots=True)
class TalkbackSessionInfo:
    """Talkback details returned by UniFi Protect."""

    rtp_url: str
    sampling_rate: int


async def async_create_talkback_session(
    hass: HomeAssistant,
    *,
    console_url: str,
    camera_id: str,
    api_key: str,
    verify_ssl: bool,
) -> TalkbackSessionInfo:
    """Open a UniFi Protect talkback session through the Protect integration API."""
    if not console_url:
        raise UniFiTalkbackError("UniFi console URL is not configured")
    if not camera_id:
        raise UniFiTalkbackError("UniFi camera id is not configured")
    if not api_key:
        raise UniFiTalkbackError("UniFi API key is not configured")

    url = (
        f"{console_url.rstrip('/')}"
        f"/proxy/protect/integration/v1/cameras/{camera_id}/talkback-session"
    )
    session = async_get_clientsession(hass, verify_ssl=verify_ssl)

    try:
        async with session.post(
            url,
            json={},
            headers={"X-API-KEY": api_key, "Accept": "application/json"},
            timeout=ClientTimeout(total=15),
        ) as response:
            if response.status < 200 or response.status >= 300:
                body = await response.text()
                raise UniFiTalkbackError(
                    f"UniFi talkback session failed with HTTP {response.status}: {body[:200]}"
                )
            payload = await response.json(content_type=None)
    except (ClientError, TimeoutError, OSError) as err:
        raise UniFiTalkbackError(f"UniFi talkback session request failed: {err}") from err

    rtp_url = payload.get("url") if isinstance(payload, dict) else None
    sampling_rate = payload.get("samplingRate", 24000) if isinstance(payload, dict) else 24000
    if not isinstance(rtp_url, str) or not rtp_url.startswith("rtp://"):
        raise UniFiTalkbackError("UniFi did not return a usable rtp:// talkback target")

    try:
        rate = int(sampling_rate)
    except (TypeError, ValueError):
        rate = 24000

    _LOGGER.debug("Created UniFi talkback session at rate %s", rate)
    return TalkbackSessionInfo(rtp_url=rtp_url, sampling_rate=rate)
