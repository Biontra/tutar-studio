"""Short, local-only speech input and output for Studio chat."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import shutil
import subprocess
from threading import BoundedSemaphore

LIMIT = 3_000_000
INPUTS = {"audio/webm":"matroska", "audio/mp4":"mov", "audio/wav":"wav", "audio/x-wav":"wav"}
VOICE_SLOT = BoundedSemaphore(1)

class VoiceUnavailable(RuntimeError):
    pass

def run(command, timeout=20):
    try:
        subprocess.run(command, check=True, timeout=timeout, stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
        raise VoiceUnavailable("Yerel ses işlemi tamamlanamadı.") from error

def ffmpeg():
    program = shutil.which("ffmpeg")
    if not program:
        raise VoiceUnavailable("Yerel ses işlemi için FFmpeg hazır değil.")
    return program

def transcribe(raw, media_type):
    fmt = INPUTS.get(media_type.split(";", 1)[0].strip().lower())
    if not fmt or not 0 < len(raw) <= LIMIT:
        raise ValueError("En fazla 20 saniyelik WebM, MP4 veya WAV ses kaydı kullan.")
    model = Path(os.environ.get("TUTAR_WHISPER_MODEL", ""))
    whisper = shutil.which("whisper-cli")
    if not whisper or not model.is_file():
        raise VoiceUnavailable("Yerel konuşma modeli hazır değil.")
    if not VOICE_SLOT.acquire(blocking=False):
        raise VoiceUnavailable("Bir ses kaydı işleniyor. Biraz sonra tekrar dene.")
    try:
        with TemporaryDirectory(prefix="tutar-speech-") as work:
            directory=Path(work)
            src=directory/"upload"
            target=directory/"speech.wav"
            prefix=directory/"asr"
            src.write_bytes(raw)
            opts=["-enable_drefs","0","-use_absolute_path","0"] if fmt=="mov" else []
            run([ffmpeg(), "-nostdin", "-loglevel", "error", "-protocol_whitelist", "file",
                 "-f", fmt, *opts, "-i", str(src), "-map", "0:a:0", "-vn", "-t", "20", "-ac", "1",
                 "-ar", "16000", "-c:a", "pcm_s16le", str(target)])
            run([whisper,"-m",str(model),"-f",str(target),"-l","tr","-t","4","-nt","-np",
                 "-otxt","-of",str(prefix)],timeout=70)
            result=" ".join(prefix.with_suffix(".txt").read_text().split())
            if not result.strip(" .[]()"):
                raise ValueError("Ses kaydında anlaşılır konuşma bulunamadı.")
            return result[:2000]
    finally:
        VOICE_SLOT.release()

def speak(text):
    if not isinstance(text, str) or not 0 < len(text.strip()) <= 3000 or "\x00" in text:
        raise ValueError("Sesli okuma için 1–3.000 karakterlik bir metin gönder.")
    if not VOICE_SLOT.acquire(blocking=False):
        raise VoiceUnavailable("Bir ses işlemi sürüyor. Biraz sonra tekrar dene.")
    try:
        with TemporaryDirectory(prefix="tutar-say-") as work:
            directory=Path(work)
            source=directory/"text.txt"
            aiff=directory/"response.aiff"
            wave=directory/"response.wav"
            source.write_text(text,encoding="utf-8")
            run(["/usr/bin/say","-v","Yelda","-f",str(source),"-o",str(aiff)],timeout=40)
            run([ffmpeg(),"-nostdin","-loglevel","error","-i",str(aiff),"-ar","22050",
                 "-ac","1","-c:a","pcm_s16le",str(wave)])
            return wave.read_bytes()
    finally:
        VOICE_SLOT.release()
