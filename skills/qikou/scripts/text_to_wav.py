import argparse
import os
import re
import sys
import time
import wave

sys.stdout.reconfigure(encoding="utf-8")


def clean_markdown_for_tts(text: str) -> str:
    text = re.sub(r"^\ufeff?---\s*\r?\n.*?\r?\n---\s*(?:\r?\n|$)", "", text, flags=re.DOTALL)
    text = re.sub(r"^\s*#{1,6}\s+", "", text, flags=re.MULTILINE)
    text = re.sub(r"(\*\*|__)(.+?)\1", r"\2", text)
    text = re.sub(r"`([^`\n]+)`", r"\1", text)
    return text.strip()


def load_gemini_api_key() -> str | None:
    env_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if env_key and env_key.strip():
        return env_key.strip()
    return None


def synthesize_with_gemini(text: str, output_path: str, voice_name: str) -> str:
    from google import genai
    from google.genai import types

    api_key = load_gemini_api_key()
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY or GOOGLE_API_KEY")
    client = genai.Client(api_key=api_key)
    last_err = None
    for attempt in range(2):
        try:
            response = client.models.generate_content(
                model="gemini-3.8-flash-tts",
                contents=text,
                config=types.GenerateContentConfig(
                    response_modalities=["AUDIO"],
                    speech_config=types.SpeechConfig(
                        voice_config=types.VoiceConfig(
                            prebuilt_voice_config=types.PrebuiltVoiceConfig(
                                voice_name=voice_name
                            )
                        )
                    ),
                ),
            )
            audio_bytes = None
            mime_type = ""
            for part in getattr(response, "parts", []) or []:
                inline = getattr(part, "inline_data", None)
                if inline and getattr(inline, "data", None):
                    audio_bytes = inline.data
                    mime_type = getattr(inline, "mime_type", "") or ""
                    break
            if not audio_bytes:
                raise RuntimeError("Empty audio response")
            if audio_bytes[:4] == b"RIFF":
                with open(output_path, "wb") as f:
                    f.write(audio_bytes)
            else:
                rate_match = re.search(r"rate=(\d+)", mime_type)
                sample_rate = int(rate_match.group(1)) if rate_match else 24000
                with wave.open(output_path, "wb") as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(2)
                    wf.setframerate(sample_rate)
                    wf.writeframes(audio_bytes)
            return output_path
        except Exception as exc:
            last_err = type(exc).__name__
            if attempt == 0:
                time.sleep(5)
            else:
                raise RuntimeError(f"Gemini TTS failed: {last_err}") from None
    raise RuntimeError(f"Gemini TTS failed: {last_err}")


def synthesize_with_sapi(text: str, output_path: str) -> str:
    import win32com.client

    speaker = win32com.client.Dispatch("SAPI.SpVoice")
    filestream = win32com.client.Dispatch("SAPI.SpFileStream")
    filestream.Open(output_path, 3, False)
    speaker.AudioOutputStream = filestream
    speaker.Speak(text)
    filestream.Close()
    return output_path


def parse_args():
    parser = argparse.ArgumentParser(description="Generate speech WAV for qikou")
    parser.add_argument("target", nargs="?", help="Input text file path or literal text")
    parser.add_argument("output", nargs="?", default="cadence.wav", help="Output WAV path")
    parser.add_argument("--engine", choices=["auto", "gemini", "sapi"], default="auto")
    parser.add_argument("--voice", default="Aoede")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    if args.target:
        if os.path.exists(args.target):
            with open(args.target, "r", encoding="utf-8") as f:
                raw_content = f.read()
        else:
            raw_content = args.target
    else:
        raw_content = sys.stdin.read()

    content = clean_markdown_for_tts(raw_content)
    if not content:
        print("错误：未提供有效待测文本。")
        sys.exit(1)

    wav_file = os.path.abspath(args.output)
    os.makedirs(os.path.dirname(wav_file), exist_ok=True)

    if args.engine == "sapi":
        synthesize_with_sapi(content, wav_file)
        print(f"音频已生成 [windows-sapi]: {wav_file}")
    elif args.engine == "gemini":
        synthesize_with_gemini(content, wav_file, args.voice)
        print(f"音频已生成 [gemini-3.8-flash-tts]: {wav_file}")
    else:
        try:
            synthesize_with_gemini(content, wav_file, args.voice)
            print(f"音频已生成 [gemini-3.8-flash-tts]: {wav_file}")
        except Exception:
            synthesize_with_sapi(content, wav_file)
            print(f"音频已生成 [windows-sapi]: {wav_file}")
