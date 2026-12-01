"""Read PCM WAV files supported by the Windows runtime."""

import wave


MAX_PCM_BYTES = 64 * 1024 * 1024


def read_pcm(path, *, validate_only=False):
    try:
        with wave.open(str(path), "rb") as audio:
            channels, width, rate, frames, _, _ = audio.getparams()
            if not 1 <= channels <= 8 or not 1 <= width <= 4 or not 1000 <= rate <= 200000:
                raise ValueError("Unsupported PCM WAV channels, sample width or sample rate.")
            align = channels * width
            if not 0 < frames * align <= MAX_PCM_BYTES:
                raise ValueError("WAV must contain audio and fit within 64 MiB of PCM data.")
            if validate_only:
                remaining = frames
                while remaining:
                    count = min(remaining, 65536 // align)
                    if len(audio.readframes(count)) != count * align:
                        raise ValueError("WAV audio data is truncated.")
                    remaining -= count
                return None
            samples = audio.readframes(frames)
            if len(samples) != frames * align:
                raise ValueError("WAV audio data is truncated.")
            return channels, width, rate, samples
    except (wave.Error, EOFError, ZeroDivisionError) as exc:
        raise ValueError(f"Invalid PCM WAV: {path.name}") from exc
