import argparse
import base64
import io
import os
import re
import sys
from pathlib import Path

import requests
from gtts import gTTS
from pypdf import PdfReader

GOOGLE_TTS_URL = "https://texttospeech.googleapis.com/v1/text:synthesize"
MAX_CHUNK_CHARS = 4500


def extract_text_from_pdf(pdf_path: Path) -> str:
    reader = PdfReader(str(pdf_path))
    pages_text = []
    for page in reader.pages:
        text = page.extract_text() or ""
        cleaned = re.sub(r"\s+", " ", text).strip()
        if cleaned:
            pages_text.append(cleaned)
    return "\n\n".join(pages_text)


def split_text_into_chunks(text: str, max_chars: int = MAX_CHUNK_CHARS) -> list[str]:
    chunks = []
    remaining = text.strip()
    while remaining:
        if len(remaining) <= max_chars:
            chunks.append(remaining)
            break
        split_at = remaining.rfind(". ", 0, max_chars)
        if split_at == -1:
            split_at = remaining.rfind(" ", 0, max_chars)
        if split_at == -1:
            split_at = max_chars
        else:
            split_at += 1
        chunks.append(remaining[:split_at].strip())
        remaining = remaining[split_at:].strip()
    return [c for c in chunks if c]


def synthesize_gtts(text: str, lang: str = "en") -> bytes:
    tts = gTTS(text=text, lang=lang, slow=False)
    buffer = io.BytesIO()
    tts.write_to_fp(buffer)
    return buffer.getvalue()


def synthesize_google_cloud(text: str, api_key: str, lang: str = "en-US") -> bytes:
    payload = {
        "input": {"text": text},
        "voice": {"languageCode": lang, "ssmlGender": "NEUTRAL"},
        "audioConfig": {"audioEncoding": "MP3"},
    }
    response = requests.post(
        GOOGLE_TTS_URL,
        params={"key": api_key},
        json=payload,
        timeout=30,
    )
    response.raise_for_status()
    audio_b64 = response.json()["audioContent"]
    return base64.b64decode(audio_b64)


def convert_pdf_to_audiobook(
    pdf_path: Path,
    output_path: Path,
    provider: str = "gtts",
    lang: str = "en",
) -> None:
    if not pdf_path.is_file():
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    print(f"Extracting text from {pdf_path.name}...")
    text = extract_text_from_pdf(pdf_path)
    if not text:
        raise ValueError("No readable text found in the PDF.")

    chunks = split_text_into_chunks(text)
    print(f"Extracted {len(text)} characters across {len(chunks)} chunk(s).")

    api_key = os.environ.get("GOOGLE_TTS_API_KEY", "")
    if provider == "google" and not api_key:
        raise EnvironmentError(
            "GOOGLE_TTS_API_KEY environment variable is required for --provider google."
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("wb") as out_file:
        for idx, chunk in enumerate(chunks, start=1):
            print(f"Synthesizing chunk {idx}/{len(chunks)}...")
            if provider == "google":
                audio_bytes = synthesize_google_cloud(chunk, api_key=api_key, lang=lang)
            else:
                audio_bytes = synthesize_gtts(chunk, lang=lang)
            out_file.write(audio_bytes)

    print(f"Audiobook saved to {output_path}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Convert a PDF file into an MP3 audiobook."
    )
    parser.add_argument("pdf", nargs="?", help="Path to the input PDF file.")
    parser.add_argument(
        "-o", "--output", help="Path to the output MP3 file (defaults to <pdf_name>.mp3)."
    )
    parser.add_argument(
        "--provider",
        choices=["gtts", "google"],
        default="gtts",
        help="TTS provider: 'gtts' (free, default) or 'google' (Google Cloud TTS API).",
    )
    parser.add_argument(
        "--lang",
        default="en",
        help="Language code (e.g. 'en' for gtts, 'en-US' for google).",
    )
    args = parser.parse_args()

    pdf_input = args.pdf or input("Enter path to PDF file: ").strip()
    if not pdf_input:
        print("Error: No PDF path provided.", file=sys.stderr)
        return 1

    pdf_path = Path(pdf_input).expanduser().resolve()
    output_path = (
        Path(args.output).expanduser().resolve()
        if args.output
        else pdf_path.with_suffix(".mp3")
    )

    try:
        convert_pdf_to_audiobook(
            pdf_path=pdf_path,
            output_path=output_path,
            provider=args.provider,
            lang=args.lang,
        )
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
