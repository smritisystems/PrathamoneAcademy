# /**
#  * @file        render_executive_deck_video.py
#  * @project     PrathamOne Academy Coaching Institute Management System
#  * @module      scripts
#  *
#  * @author      Jawahar R. Mallah
#  * @organization Smritisys & AITDL Networks
#  * @client      Prashant Academy Coaching Institute
#  * @copyright   Copyright (c) 2026 PrathamOne EduOS
#  * @license     Proprietary
#  *
#  * @version     1.207.0
#  * @created     2026-12-03
#  * @updated     2026-12-03
#  *
#  * @description Headlessly renders a 2.5+ minute 1080p Voice-Over Video MP4, 1920x1080 slide PNGs, SRT subtitles, and a Google Flow SceneBuilder Production Kit directly from PrathamOne_EduOS_Executive_Deck_v1.207.0.pptx.
#  */

from __future__ import annotations

import asyncio
import math
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import av
import edge_tts
import imageio_ffmpeg
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent
COMMERCIAL_DIR = ROOT / "docs" / "assets" / "commercial"

PPTX_PATH = COMMERCIAL_DIR / "PrathamOne_EduOS_Executive_Deck_v1.207.0.pptx"
SLIDES_DIR = COMMERCIAL_DIR / "executive_deck_slides"
OUTPUT_MP4 = COMMERCIAL_DIR / "PrathamOne_EduOS_Executive_Deck_Video_v1.207.0.mp4"
OUTPUT_SRT = COMMERCIAL_DIR / "PrathamOne_EduOS_Executive_Deck_Video_v1.207.0.srt"
FLOW_KIT_MD = COMMERCIAL_DIR / "PrathamOne_EduOS_Executive_Deck_GoogleFlow_Kit_v1.207.0.md"

VOICE = "en-IN-NeerjaNeural"
VOICE_CANDIDATES = ["en-IN-NeerjaNeural", "en-IN-NeerjaExpressiveNeural", "en-IN-PrabhatNeural", "en-US-AndrewNeural"]
RATE = "-3%"

SLIDE_SEGMENTS: list[dict[str, str]] = [
    {
        "slide": "Slide1.png",
        "title": "01 · Campus-First Operating System (v1.207.0)",
        "flow_prompt": "Subtle 3D push-in onto crisp executive title frame on studio display with warm orange #EB8B3A rim glow; corporate chime ambience.",
        "vo": (
            "Running a coaching institute shouldn't mean handing your most valuable asset, "
            "your student leads and fee records, to an external cloud vendor. "
            "Introducing PrathamOne EduOS version 1.207.0, the Campus-First Operating System "
            "engineered for Indian coaching institutes by SmritiSys and AITDL Networks."
        ),
    },
    {
        "slide": "Slide2.png",
        "title": "02 · Campus-First vs Vendor Cloud SaaS",
        "flow_prompt": "Smooth horizontal glide highlighting the green Campus PC sovereignty column; crisp typography, zero distortion.",
        "vo": (
            "Think about what happens with typical multi-tenant cloud software. "
            "Your enquiries sit on third-party servers, counsellors can export student phone lists in seconds, "
            "an internet drop freezes reception billing, and delayed payments can lock your account. "
            "With PrathamOne EduOS, everything runs 100 percent on your campus Windows PC, "
            "giving you complete physical data ownership forever."
        ),
    },
    {
        "slide": "Slide3.png",
        "title": "03 · Campus Wi-Fi LAN Architecture (<5 ms)",
        "flow_prompt": "Slow zoom across Host PC, Local Wi-Fi Router, and Unlimited Desks with subtle orange connection light pulses.",
        "vo": (
            "Just one signed Windows desktop powers your entire coaching centre over your existing campus Wi-Fi router "
            "at under five milliseconds, without external broadband. "
            "Counsellors, cashiers, and faculty open Chrome, Edge, or the desktop app simultaneously "
            "from their own laptops or tablets, with zero per-user seat fees."
        ),
    },
    {
        "slide": "Slide4.png",
        "title": "04 · 33 Connected Workspaces (Single Source of Truth)",
        "flow_prompt": "Crisp parallax pan across the six module pillars: Admissions CRM, Courses & Library, EduBoard, Exams, Finance, and Security Vault.",
        "vo": (
            "Thirty-three deeply connected workspaces operate on one canonical record, "
            "what we call Single Source of Truth. From your nine-tab Admissions CRM and offline Digital Library packs, "
            "to interactive EduBoard classrooms, QR attendance, negative-marking exams, and SmritiBooks financial ledgers, "
            "every department stays aligned automatically."
        ),
    },
    {
        "slide": "Slide5.png",
        "title": "05 · CodeX Privacy Masking & Anti-Fraud Ledgers",
        "flow_prompt": "Focused zoom toward the CodeX Privacy Studio panel alongside View-First protection and 7-table immutable ledger rules.",
        "vo": (
            "Worried about staff poaching student inquiries or silent fee edits? "
            "CodeX Privacy Studio masks contact numbers across daily screens unless unlocked with an authorized PIN. "
            "Combined with default View-First protection, seven-table permanent delete blocks, "
            "and daily cash drawer denomination closing, internal leakage and cash fraud stop."
        ),
    },
    {
        "slide": "Slide6.png",
        "title": "06 · AES-256-GCM .edu v3 Vaults & DPDP Act",
        "flow_prompt": "Clean pan across Cryptographic Vaults, 52 Cython Authenticode Binaries, In-Place Upgrades, and DPDP Act 2023 compliance bar.",
        "vo": (
            "Every backup encrypts student, academic, and ledger records into a triple-key AES-256-GCM edu-v3 vault "
            "directly on your drive or USB stick. All four executables are Authenticode-signed, "
            "with automatic pre-upgrade database snapshots, keeping minor student data strictly on-campus "
            "and DPDP Act compliant by design."
        ),
    },
    {
        "slide": "Slide7.png",
        "title": "07 · Migrate from Excel or Cloud CRM in 15 Minutes",
        "flow_prompt": "Horizontal glide across Upload XLSX, Auto-Header Cleanse, and 1-Click Ledger Go-Live cards.",
        "vo": (
            "Already maintaining batches in Excel spreadsheets or a legacy cloud CRM? "
            "Simply upload your XLSX or CSV register. PrathamOne's smart parser validates ten-digit Indian mobile numbers, "
            "detects duplicate entries, and converts pending fee installments in fifteen minutes with complimentary engineering review."
        ),
    },
    {
        "slide": "Slide8.png",
        "title": "08 · Foundation, NEET/JEE & Commerce Fit",
        "flow_prompt": "Three-column pan across Foundation Boards, Competitive NEET/JEE, and Commerce CA Faculty Payroll cards.",
        "vo": (
            "Whether you run Class 8 to 12 CBSE, ICSE, or State Board foundation courses, "
            "competitive NEET and JEE test-prep academies with dynamic percentile reshuffling, "
            "or Commerce and CA institutes needing lecture-wise visiting faculty payroll, "
            "PrathamOne is pre-configured right out of the box."
        ),
    },
    {
        "slide": "Slide9.png",
        "title": "09 · Transparent Pricing & ₹1.5L–₹2.4L 3-Year TCO Savings",
        "flow_prompt": "Zoom highlight on Professional Institute ₹24,999/yr / ₹69,999 perpetual and the emerald 3-Year Savings row.",
        "vo": (
            "Best of all, pay zero per-student cloud tax. Starter Campus is 14,999 rupees per year for up to 250 students, "
            "or 39,999 perpetual. Professional Unlimited, including a 3-Year Rate Lock and full pro-rata upgrade credit, "
            "is 24,999 rupees per year or 69,999 perpetual, saving 1.5 to 2.4 Lakh rupees over three years."
        ),
    },
    {
        "slide": "Slide10.png",
        "title": "10 · 48-Hour Go-Live & Wi-Fi-Off Demo (+91 9323 023 007)",
        "flow_prompt": "Smooth settle onto the deep navy Book a Live Wi-Fi-Off Demonstration card with contact details.",
        "vo": (
            "Get started in 48 hours with our free 30-day offline evaluation and safe PA001-DEMO training sandbox. "
            "Download directly from prathamone.com, or call and WhatsApp 9323 023 007 for a live 15-minute Wi-Fi-off walkthrough. "
            "PrathamOne EduOS: Coaching Management, Simplified."
        ),
    },
]


def export_slides_via_powerpoint() -> None:
    """Export every slide of PrathamOne_EduOS_Executive_Deck_v1.207.0.pptx cleanly at 1920x1080 PNG."""
    SLIDES_DIR.mkdir(parents=True, exist_ok=True)
    if all((SLIDES_DIR / seg["slide"]).exists() and (SLIDES_DIR / seg["slide"]).stat().st_size > 10000 for seg in SLIDE_SEGMENTS):
        if all((SLIDES_DIR / seg["slide"]).stat().st_mtime >= PPTX_PATH.stat().st_mtime for seg in SLIDE_SEGMENTS):
            print(f"[SLIDES] Using {len(SLIDE_SEGMENTS)} fresh 1920x1080 PNG slides in {SLIDES_DIR}")
            return
    ps_script = f"""
    $ErrorActionPreference = 'Stop'
    $ppt = New-Object -ComObject PowerPoint.Application
    try {{
        $pres = $ppt.Presentations.Open('{PPTX_PATH}', $true, $false, $false)
        try {{
            $pres.Export('{SLIDES_DIR}', 'PNG', 1920, 1080)
        }} finally {{
            $pres.Close()
        }}
    }} finally {{
        $ppt.Quit()
    }}
    """
    subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], check=True)
    for seg in SLIDE_SEGMENTS:
        p = SLIDES_DIR / seg["slide"]
        if not p.exists():
            raise FileNotFoundError(f"Expected exported slide missing: {p}")
    print(f"[SLIDES] Exported {len(SLIDE_SEGMENTS)} crisp 1920x1080 PNG slides to {SLIDES_DIR}")


async def _tts_chapter(ffmpeg_exe: str, idx: int, text: str, tmp_dir: Path) -> tuple[Path, float]:
    """Synthesize a single chapter via edge-tts (with multi-voice & SAPI offline fallback) and master to 48kHz stereo -16 LUFS WAV."""
    raw_mp3 = tmp_dir / f"vo_{idx:02d}.mp3"
    raw_sapi_wav = tmp_dir / f"vo_{idx:02d}_sapi.wav"
    out_wav = tmp_dir / f"vo_{idx:02d}.wav"
    audio_src: Path | None = None

    for v in VOICE_CANDIDATES:
        try:
            communicate = edge_tts.Communicate(text, v, rate=RATE)
            await communicate.save(str(raw_mp3))
            if raw_mp3.exists() and raw_mp3.stat().st_size > 1024:
                audio_src = raw_mp3
                break
        except Exception:
            continue

    if audio_src is None:
        safe_text = text.replace("'", "''")
        ps_tts = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            "$s.Rate = -1; "
            f"$s.SetOutputToWaveFile('{raw_sapi_wav}'); "
            f"$s.Speak('{safe_text}'); "
            "$s.Dispose()"
        )
        subprocess.run(["powershell", "-NoProfile", "-Command", ps_tts], check=True)
        audio_src = raw_sapi_wav

    filter_chain = (
        "highpass=f=85,"
        "equalizer=f=320:t=q:w=1.5:g=-3,"
        "equalizer=f=4500:t=q:w=1.2:g=4.5,"
        "acompressor=threshold=-18dB:ratio=3:attack=10:release=120,"
        "loudnorm=I=-16:TP=-1.5:LRA=7"
    )
    subprocess.run(
        [ffmpeg_exe, "-y", "-i", str(audio_src), "-af", filter_chain, "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(out_wav)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    with wave.open(str(out_wav), "rb") as w:
        dur = float(w.getnframes()) / float(w.getframerate())
    return out_wav, dur


def _write_ambient_bed(wav_path: Path, total_sec: float) -> None:
    """Generate a subtle warm harmonic corporate ambient pad WAV (48kHz stereo) with fade-in/out."""
    sr = 48000
    n_samples = int(math.ceil(total_sec * sr))
    t = np.arange(n_samples, dtype=np.float32) / sr

    # Warm Cmaj9 / Fmaj7 harmonic pad slowly breathing at 0.08 Hz
    env = 0.65 + 0.35 * np.sin(2.0 * np.pi * 0.08 * t)
    sig = (
        0.42 * np.sin(2.0 * np.pi * 130.81 * t)
        + 0.30 * np.sin(2.0 * np.pi * 196.00 * t)
        + 0.18 * np.sin(2.0 * np.pi * 246.94 * t)
        + 0.10 * np.sin(2.0 * np.pi * 293.66 * t)
    ) * env

    fade_n = min(int(1.8 * sr), n_samples // 4)
    if fade_n > 0:
        sig[:fade_n] *= np.linspace(0.0, 1.0, fade_n, dtype=np.float32)
        sig[-fade_n:] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)

    # Very subtle bed amplitude (-25 dB below speech)
    pcm = np.clip(sig * 0.035 * 32767.0, -32767, 32767).astype(np.int16)
    stereo = np.column_stack((pcm, pcm)).ravel()
    with wave.open(str(wav_path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(stereo.tobytes())


def _fmt_srt_ts(sec: float) -> str:
    ms = int(round(max(0.0, sec) * 1000))
    hh, rem = divmod(ms, 3600000)
    mm, rem = divmod(rem, 60000)
    ss, msec = divmod(rem, 1000)
    return f"{hh:02d}:{mm:02d}:{ss:02d},{msec:03d}"


def _write_flow_kit_and_srt(timings: list[tuple[float, float, dict[str, str]]]) -> None:
    """Save synchronized SRT subtitles and ready-to-paste Google Flow SceneBuilder Markdown kit."""
    srt_lines: list[str] = []
    kit_lines: list[str] = [
        "# PrathamOne EduOS v1.207.0 — Google Flow & SceneBuilder Video Production Kit",
        "",
        f"**Source Deck:** `docs/assets/commercial/{PPTX_PATH.name}` (`1920x1080` PNGs in `executive_deck_slides/`)",
        f"**Rendered Video:** `docs/assets/commercial/{OUTPUT_MP4.name}`",
        f"**Subtitles:** `docs/assets/commercial/{OUTPUT_SRT.name}`",
        f"**Voice:** `{VOICE}` (`rate={RATE}`, broadcast `-16 LUFS` 48kHz stereo)",
        "",
        "## Scene-by-Scene Timeline & Google Flow Prompts",
        "",
        "| Slide | Timecode | Duration | Slide PNG Asset | Google Flow Motion / B-Roll Prompt |",
        "| :--- | :--- | :---: | :--- | :--- |",
    ]

    for idx, (t_start, t_end, seg) in enumerate(timings, start=1):
        dur = t_end - t_start
        srt_lines.extend([str(idx), f"{_fmt_srt_ts(t_start)} --> {_fmt_srt_ts(t_end)}", seg["vo"], ""])
        kit_lines.append(
            f"| **{idx:02d}** ({seg['title']}) | `{_fmt_srt_ts(t_start)[:-4]} - {_fmt_srt_ts(t_end)[:-4]}` | `{dur:.1f}s` | `{seg['slide']}` | {seg['flow_prompt']} |"
        )

    kit_lines.extend(["", "## Complete Timed Voice-Over Script", ""])
    for idx, (t_start, t_end, seg) in enumerate(timings, start=1):
        kit_lines.append(f"### Scene {idx:02d} — {seg['title']} (`{t_start:.1f}s` -> `{t_end:.1f}s`)")
        kit_lines.append(f"> {seg['vo']}")
        kit_lines.append("")

    OUTPUT_SRT.write_text("\n".join(srt_lines), encoding="utf-8")
    FLOW_KIT_MD.write_text("\n".join(kit_lines), encoding="utf-8")


async def build_video_async() -> None:
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    export_slides_via_powerpoint()

    with tempfile.TemporaryDirectory(prefix="prathamone_deck_vid_") as td:
        tmp_dir = Path(td)
        chapter_data: list[tuple[Path, float, dict[str, str]]] = []
        print(f"[TTS] Synthesizing {len(SLIDE_SEGMENTS)} chapters via {VOICE}...")

        for idx, seg in enumerate(SLIDE_SEGMENTS, start=1):
            wav_path, vo_dur = await _tts_chapter(ffmpeg_exe, idx, seg["vo"], tmp_dir)
            # Pad each slide cleanly (0.55s pre-roll + 0.85s hold) & keep comfortable minimum >= 12.5s
            seg_dur = max(12.5, round(vo_dur + 1.4, 2))
            chapter_data.append((wav_path, seg_dur, seg))
            print(f"  Slide {idx:02d}: VO={vo_dur:.2f}s -> Segment={seg_dur:.2f}s")

        seg_videos: list[Path] = []
        seg_audios: list[Path] = []
        timings: list[tuple[float, float, dict[str, str]]] = []
        cursor = 0.0

        print("[VIDEO] Rendering 1080p Ken Burns slide clips...")
        for idx, (wav_path, seg_dur, seg) in enumerate(chapter_data, start=1):
            slide_png = SLIDES_DIR / seg["slide"]
            seg_mp4 = tmp_dir / f"seg_{idx:02d}.mp4"
            pad_wav = tmp_dir / f"aud_{idx:02d}.wav"
            frames = int(math.ceil(seg_dur * 30))

            # Subtle jitter-free Ken Burns (pre-scaled 2x -> 3840x2160) with gentle zoom-in / alternate drift
            if idx % 2 == 1:
                z_expr = "min(zoom+0.00018,1.06)"
                x_expr = "iw/2-(iw/zoom/2)"
                y_expr = "ih/2-(ih/zoom/2)"
            else:
                z_expr = "1.05"
                x_expr = f"(iw-iw/zoom)*on/{max(1, frames)}"
                y_expr = "ih/2-(ih/zoom/2)"

            vf = (
                f"scale=3840:2160,"
                f"zoompan=z='{z_expr}':d={frames}:x='{x_expr}':y='{y_expr}':s=1920x1080:fps=30,"
                f"fade=t=in:st=0:d=0.45,fade=t=out:st={max(0.5, seg_dur - 0.45):.2f}:d=0.45,"
                f"format=yuv420p"
            )
            subprocess.run(
                [ffmpeg_exe, "-y", "-loop", "1", "-i", str(slide_png), "-t", f"{seg_dur:.2f}", "-vf", vf, "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-r", "30", "-an", str(seg_mp4)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

            # Pad VO WAV cleanly (0.55s silence before speaking, apad to exact seg_dur)
            subprocess.run(
                [ffmpeg_exe, "-y", "-i", str(wav_path), "-af", f"adelay=550|550,apad=whole_dur={seg_dur:.2f}", "-t", f"{seg_dur:.2f}", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(pad_wav)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

            seg_videos.append(seg_mp4)
            seg_audios.append(pad_wav)
            timings.append((cursor, cursor + seg_dur, seg))
            cursor += seg_dur

        total_dur = cursor
        vid_list = tmp_dir / "vlist.txt"
        aud_list = tmp_dir / "alist.txt"
        vid_list.write_text("\n".join(f"file '{p.as_posix()}'" for p in seg_videos), encoding="utf-8")
        aud_list.write_text("\n".join(f"file '{p.as_posix()}'" for p in seg_audios), encoding="utf-8")

        concat_vid = tmp_dir / "concat_video.mp4"
        concat_vo = tmp_dir / "concat_vo.wav"
        bed_wav = tmp_dir / "ambient_bed.wav"
        mix_wav = tmp_dir / "master_audio.wav"

        subprocess.run([ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", str(vid_list), "-c", "copy", str(concat_vid)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run([ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", str(aud_list), "-c", "copy", str(concat_vo)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        _write_ambient_bed(bed_wav, total_dur)
        subprocess.run(
            [ffmpeg_exe, "-y", "-i", str(concat_vo), "-i", str(bed_wav), "-filter_complex", "[0:a][1:a]amix=inputs=2:duration=first:weights=1 0.85,alimiter=limit=0.95[aout]", "-map", "[aout]", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(mix_wav)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        print(f"[MUX] Encoding master 1080p MP4 ({total_dur:.2f}s) -> {OUTPUT_MP4.name}...")
        subprocess.run(
            [
                ffmpeg_exe,
                "-y",
                "-i",
                str(concat_vid),
                "-i",
                str(mix_wav),
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-movflags",
                "+faststart",
                str(OUTPUT_MP4),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        _write_flow_kit_and_srt(timings)

    c = av.open(str(OUTPUT_MP4))
    v = c.streams.video[0]
    a = c.streams.audio[0]
    dur = float(v.duration * v.time_base) if v.duration else (float(c.duration / av.time_base) if c.duration else 0.0)
    print(f"[DONE] {OUTPUT_MP4} | {v.width}x{v.height} | audio={a.rate}Hz ch={a.channels} | {dur:.2f}s ({dur/60:.2f} min) | {OUTPUT_MP4.stat().st_size} bytes")
    c.close()


if __name__ == "__main__":
    asyncio.run(build_video_async())
