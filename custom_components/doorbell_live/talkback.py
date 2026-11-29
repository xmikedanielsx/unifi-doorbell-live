"""Live PCM to UniFi RTP talkback bridge."""

from __future__ import annotations

import asyncio
import contextlib
from fractions import Fraction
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
        self._lock = asyncio.Lock()
        self._encoder: str | None = None
        self._av_container: Any | None = None
        self._av_stream: Any | None = None
        self._av_time_base: Fraction | None = None
        self._samples_sent = 0
        self._started_at = 0.0

    async def async_start(self) -> None:
        """Start a real-time Opus RTP encoder for the browser PCM stream."""
        try:
            await self._async_start_pyav()
            self._encoder = "pyav"
            return
        except ImportError:
            _LOGGER.debug("PyAV is unavailable; using ffmpeg for talkback")
        except Exception as err:
            _LOGGER.debug("PyAV talkback setup failed (%s); trying ffmpeg", err)
            self._close_pyav()

        await self._async_start_ffmpeg()
        self._encoder = "ffmpeg"

    async def _async_start_pyav(self) -> None:
        """Use the PyAV library already shipped with Home Assistant's stream integration."""
        import av

        self._av_container = av.open(
            self.rtp_url,
            "w",
            format="rtp",
            options={"payload_type": "97"},
        )
        self._av_stream = self._av_container.add_stream(
            "libopus", rate=self.sampling_rate
        )
        self._av_stream.layout = "mono"
        self._av_stream.bit_rate = 32000
        self._av_time_base = Fraction(1, self.sampling_rate)
        self._samples_sent = 0
        self._started_at = asyncio.get_running_loop().time()

    async def _async_start_ffmpeg(self) -> None:
        """Fallback encoder for HA installs without PyAV."""
        ffmpeg = self.ffmpeg_path or shutil.which("ffmpeg")
        if not ffmpeg:
            raise RuntimeError(
                "No audio encoder is available. Install PyAV or set ffmpeg_path "
                "in doorbell_live.yaml."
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
        """Write little-endian 16-bit mono PCM to the active encoder."""
        if self._closed or self._encoder is None:
            raise RuntimeError("Talkback session is closed")
        if len(pcm) % 2:
            raise RuntimeError("Talkback PCM chunk must contain 16-bit samples")

        async with self._lock:
            if self._encoder == "pyav":
                await self._async_write_pyav(pcm)
            else:
                await self._async_write_ffmpeg(pcm)

    async def _async_write_pyav(self, pcm: bytes) -> None:
        import av

        samples = len(pcm) // 2
        if not samples:
            return
        if (
            self._av_container is None
            or self._av_stream is None
            or self._av_time_base is None
        ):
            raise RuntimeError("PyAV talkback encoder is not initialized")

        frame = av.AudioFrame(format="s16", layout="mono", samples=samples)
        frame.planes[0].update(pcm)
        frame.sample_rate = self.sampling_rate
        frame.pts = self._samples_sent
        frame.time_base = self._av_time_base

        for packet in self._av_stream.encode(frame):
            self._av_container.mux(packet)

        self._samples_sent += samples
        delay = (
            self._started_at
            + self._samples_sent / self.sampling_rate
            - asyncio.get_running_loop().time()
        )
        if delay > 0:
            await asyncio.sleep(delay)

    async def _async_write_ffmpeg(self, pcm: bytes) -> None:
        if self.process is None or self.process.stdin is None:
            raise RuntimeError("Talkback encoder is closed")
        if self.process.returncode is not None:
            raise RuntimeError("Talkback encoder stopped unexpectedly")
        self.process.stdin.write(pcm)
        with contextlib.suppress(Exception):
            await self.process.stdin.drain()

    def _close_pyav(self) -> None:
        container = self._av_container
        stream = self._av_stream
        self._av_container = None
        self._av_stream = None
        self._av_time_base = None
        if container is None:
            return
        with contextlib.suppress(Exception):
            if stream is not None:
                for packet in stream.encode(None):
                    container.mux(packet)
        with contextlib.suppress(Exception):
            container.close()

    async def async_close(self) -> None:
        """Close the active encoder."""
        if self._closed:
            return
        self._closed = True

        if self._encoder == "pyav":
            self._close_pyav()
            return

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
            "encoder": self._encoder,
            "running": not self._closed,
        }
