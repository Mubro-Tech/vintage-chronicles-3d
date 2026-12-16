#!/usr/bin/env python3
"""Free Microsoft Edge neural TTS fallback with exact WordBoundary timing."""
import argparse
import asyncio
import os
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import voice_in


async def synth(text, voice, rate, out):
    import edge_tts
    proxy = os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY")
    connector = None
    ca = os.environ.get("SSL_CERT_FILE")
    if ca and pathlib.Path(ca).exists():
        import ssl
        import aiohttp
        ctx = ssl.create_default_context(cafile=ca)
        connector = aiohttp.TCPConnector(ssl=ctx)
        import edge_tts.communicate as _ec
        _ec.SSL_CTX = ctx
    com = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary", proxy=proxy, connector=connector)
    words, audio = [], bytearray()
    async for ch in com.stream():
        if ch["type"] == "audio":
            audio += ch["data"]
        elif ch["type"] == "WordBoundary":
            t0 = ch["offset"] / 1e7
            words.append((ch["text"], round(t0, 3), round(t0 + ch["duration"] / 1e7, 3)))
    out.write_bytes(bytes(audio))
    return words


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--voice", default="en-US-AndrewNeural")
    ap.add_argument("--rate", default="+4%")
    a = ap.parse_args()

    proj = pathlib.Path(a.project).resolve()
    (proj / "build").mkdir(parents=True, exist_ok=True)
    lines = voice_in.read_script(proj)
    raw = proj / "build" / "edge_raw.mp3"
    spoken = asyncio.run(synth(" ".join(lines), a.voice, a.rate, raw))
    if not spoken:
        raise SystemExit("Edge-TTS failed to return word boundaries.")

    voice = proj / "build" / "voice.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-ac", "1", "-ar", "44100", "-c:a", "libmp3lame", "-b:a", "192k", str(voice)],
        check=True,
    )
    raw.unlink(missing_ok=True)
    duration = len(voice_in.load_audio(voice)) / voice_in.SR
    tokens = [w for ln in lines for w in ln.split()]
    times, _, found = voice_in.align_tokens(tokens, spoken, spoken[0][1])
    words, total_dur = voice_in.write_words(proj, lines, times, f"edge-tts:{a.voice}", found, duration)
    print(f"voice -> {voice}\nwords -> {proj / 'build/words.json'} ({len(words)} words, {total_dur:.2f} s @ 30fps)")


if __name__ == "__main__":
    main()