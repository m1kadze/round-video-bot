import asyncio
import math
from pathlib import Path


class VideoProcessingError(RuntimeError):
    pass


class InputVideoTooLargeError(RuntimeError):
    pass


class FFmpegService:
    def __init__(self, size: int) -> None:
        self.size = size

    async def normalize(self, source: Path, output: Path) -> None:
        video_filter = (
            f"scale={self.size}:{self.size}:force_original_aspect_ratio=increase,"
            f"crop={self.size}:{self.size},setsar=1,fps=30,format=yuv420p"
        )
        command = ["ffmpeg", "-y", "-i", str(source)]
        if await self._has_audio(source):
            command.extend(["-map", "0:v:0", "-map", "0:a:0"])
        else:
            # Both normalized clips need audio streams for FFmpeg's concat filter.
            command.extend(
                [
                    "-f",
                    "lavfi",
                    "-i",
                    "anullsrc=channel_layout=stereo:sample_rate=48000",
                    "-map",
                    "0:v:0",
                    "-map",
                    "1:a:0",
                    "-shortest",
                ]
            )
        command.extend(
            [
                "-vf",
                video_filter,
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "23",
                "-c:a",
                "aac",
                "-b:a",
                "128k",
                "-movflags",
                "+faststart",
                str(output),
            ]
        )
        await self._run(command)

    async def join(self, first: Path, second: Path, output: Path) -> None:
        command = [
            "ffmpeg",
            "-y",
            "-i",
            str(first),
            "-i",
            str(second),
            "-filter_complex",
            "[0:v:0][0:a:0][1:v:0][1:a:0]concat=n=2:v=1:a=1[v][a]",
            "-map",
            "[v]",
            "-map",
            "[a]",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "23",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-movflags",
            "+faststart",
            str(output),
        ]
        await self._run(command)

    async def split_video_note_parts(
        self, source: Path, output_directory: Path, max_duration: int = 60
    ) -> list[Path]:
        duration = await self._duration(source)
        if duration <= max_duration:
            return [source]

        output_directory.mkdir(parents=True, exist_ok=True)
        parts: list[Path] = []
        for index in range(math.ceil(duration / max_duration)):
            start = index * max_duration
            end = min(start + max_duration, duration)
            if end - start < 3:
                continue
            part = output_directory / f"part-{index + 1:03d}.mp4"
            filters = (
                f"[0:v:0]trim=start={start}:end={end},setpts=PTS-STARTPTS[v];"
                f"[0:a:0]atrim=start={start}:end={end},asetpts=PTS-STARTPTS[a]"
            )
            command = [
                "ffmpeg",
                "-y",
                "-i",
                str(source),
                "-filter_complex",
                filters,
                "-map",
                "[v]",
                "-map",
                "[a]",
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "23",
                "-c:a",
                "aac",
                "-b:a",
                "128k",
                "-movflags",
                "+faststart",
                str(part),
            ]
            await self._run(command)
            parts.append(part)
        return parts

    async def _run(self, command: list[str]) -> None:
        process = await asyncio.create_subprocess_exec(
            *command, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE
        )
        _, stderr = await process.communicate()
        if process.returncode != 0:
            raise VideoProcessingError(stderr.decode("utf-8", errors="replace")[-1000:])

    async def _has_audio(self, source: Path) -> bool:
        process = await asyncio.create_subprocess_exec(
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "a:0",
            "-show_entries",
            "stream=index",
            "-of",
            "csv=p=0",
            str(source),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
        stdout, _ = await process.communicate()
        return process.returncode == 0 and bool(stdout.strip())

    async def _duration(self, source: Path) -> float:
        process = await asyncio.create_subprocess_exec(
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(source),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
        stdout, _ = await process.communicate()
        try:
            duration = float(stdout)
        except ValueError as error:
            raise VideoProcessingError("Unable to determine video duration") from error
        if process.returncode != 0 or duration <= 0:
            raise VideoProcessingError("Unable to determine video duration")
        return duration
