"""ffmpeg-backed PCM to UniFi RTP talkback bridge."""

from __future__ import annotations

import asyncio
import contextlib
import logging
import shutil
from typing import Any

_LOGGER = logging.getLogger(__name__)


class TalkbackSession:
    """One browser microphone stream forwarded to a UniFi RTP target."""

    def __init__(
        self,
        session_id: str,
        rtp_url: str,
        sampling_rate: int,
        ffmpeg_path: str | None,
    ) -> None:
        self.session_id = session_id
        self.rtp_url = rtp_url
        self.sampling_rate = sampling_rate
        self.ffmpeg_path = ffmpeg_path
        self.process: asyncio.subprocess.Process | None = None
        self._closed = False

    async def async_start(self) -> None:
        """Start ffmpeg reading PCM from stdin and emitting Opus RTP."""
        ffmpeg = self.ffmpeg_path or shutil.which("ffmpeg")
        if not ffmpeg:
            raise RuntimeError(
                "ffmpeg was not found. Set ffmpeg_path in doorbell_live.yaml."
            )

        command = [
            ffmpeg,
            "-hide_banner",
            "-loglevel",
            "error",
            "-re",
            "-f",
            "s16le",
            "-ar",
            str(self.sampling_rate),
            "-ac",
            "1",
            "-i",
            "pipe:0",
            "-vn",
            "-acodec",
            "libopus",
            "-application",
            "lowdelay",
            "-ar",
            str(self.sampling_rate),
            "-ac",
            "1",
            "-payload_type",
            "97",
            "-b:a",
            "32k",
            "-f",
            "rtp",
            self.rtp_url,
        ]

        self.process = await asyncio.create_subprocess_exec(
            *command,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.PIPE,
        )

    async def async_write(self, pcm: bytes) -> None:
        """Write little-endian PCM audio to ffmpeg."""
        if self._closed or self.process is None or self.process.stdin is None:
            raise RuntimeError("Talkback session is closed")
        if self.process.returncode is not None:
            raise RuntimeError("Talkback encoder stopped unexpectedly")
        self.process.stdin.write(pcm)
        with contextlib.suppress(Exception):
            await self.process.stdin.drain()

    async def async_close(self) -> None:
        """Close the talkback encoder."""
        if self._closed:
            return
        self._closed = True

        process = self.process
        if process is None:
            return

        if process.stdin is not None and not process.stdin.is_closing():
            process.stdin.close()
            with contextlib.suppress(Exception):
                await process.stdin.wait_closed()

        if process.returncode is None:
            process.terminate()
            try:
                await asyncio.wait_for(process.wait(), timeout=2)
            except asyncio.TimeoutError:
                process.kill()
                with contextlib.suppress(Exception):
                    await process.wait()

        stderr = process.stderr
        if stderr is not None:
            data = b""
            with contextlib.suppress(Exception):
                data = await asyncio.wait_for(stderr.read(), timeout=0.5)
            if data:
                _LOGGER.debug("ffmpeg talkback stderr: %s", data.decode(errors="replace")[:500])

    def as_dict(self) -> dict[str, Any]:
        """Return a safe status dict."""
        return {
            "session_id": self.session_id,
            "sampling_rate": self.sampling_rate,
            "running": self.process is not None and self.process.returncode is None,
        }
