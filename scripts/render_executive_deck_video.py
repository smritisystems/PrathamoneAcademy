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
#  * @version     1.207.1
#  * @created     2026-12-03
#  * @updated     2026-12-03
#  *
#  * @description Renders 1080p Executive Deck Voice-Over Videos in both English and Hinglish with BGM auto-ducking (bgm_master.wav), transition chimes, animated glowing highlighters, callout pills, and a real-time lip-synced Vector/SVG Presenter Avatar.
#  */

from __future__ import annotations

import argparse
import asyncio
import math
import subprocess
import tempfile
import wave
from pathlib import Path

import av
import edge_tts
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent
COMMERCIAL_DIR = ROOT / "docs" / "assets" / "commercial"

PPTX_PATH = COMMERCIAL_DIR / "PrathamOne_EduOS_Executive_Deck_v1.207.0.pptx"
SLIDES_DIR = COMMERCIAL_DIR / "executive_deck_slides"
BGM_PATH = ROOT / "assets" / "audio" / "bgm_master.wav"

# 1 inch = 144 px (13.333" x 7.5" -> 1920 x 1080)
# Each highlight entry: (frac_start, frac_end, (x1, y1, x2, y2), color_rgb, callout_badge_text)
SLIDE_HIGHLIGHTS: dict[str, list[tuple[float, float, tuple[int, int, int, int], tuple[int, int, int], str]]] = {
    "Slide1.png": [
        (0.15, 0.55, (124, 150, 1185, 535), (235, 139, 58), "CAMPUS-FIRST OPERATING SYSTEM"),
        (0.55, 0.98, (140, 708, 1175, 912), (32, 137, 110), "33 MODULES  ·  <5 ms  ·  ₹1.5L+ SAVED"),
    ],
    "Slide2.png": [
        (0.10, 0.55, (446, 274, 1109, 958), (220, 38, 38), "CLOUD LOCK-IN & LEAD LEAKAGE RISK"),
        (0.55, 0.98, (1109, 274, 1834, 958), (32, 137, 110), "100% CAMPUS PC OWNERSHIP"),
    ],
    "Slide3.png": [
        (0.08, 0.40, (86, 281, 641, 749), (26, 26, 80), "1 WINDOWS HOST PC"),
        (0.40, 0.72, (682, 281, 1237, 749), (235, 139, 58), "WORKS WITH INTERNET OFF"),
        (0.72, 0.98, (86, 785, 1834, 950), (32, 137, 110), "LIVE WI-FI-OFF PROOF"),
    ],
    "Slide4.png": [
        (0.08, 0.52, (86, 281, 1834, 590), (26, 26, 80), "CRM · DIGITAL LIBRARY · EDUBOARD"),
        (0.52, 0.98, (86, 626, 1834, 936), (235, 139, 58), "EXAMS · SMRITIBOOKS · CODEX VAULT"),
    ],
    "Slide5.png": [
        (0.08, 0.50, (972, 281, 1833, 958), (235, 139, 58), "CODEX PIN-PROTECTED MASKING"),
        (0.50, 0.98, (86, 281, 929, 958), (32, 137, 110), "VIEW-FIRST & 7-TABLE AUDIT"),
    ],
    "Slide6.png": [
        (0.08, 0.55, (86, 281, 1834, 727), (235, 139, 58), "AES-256-GCM .EDU V3 & SIGNED EXE"),
        (0.55, 0.98, (86, 763, 1834, 950), (32, 137, 110), "DPDP ACT COMPLIANT BY DESIGN"),
    ],
    "Slide7.png": [
        (0.08, 0.38, (86, 288, 641, 749), (26, 26, 80), "STEP 01 · UPLOAD EXCEL / CSV"),
        (0.38, 0.70, (682, 288, 1237, 749), (235, 139, 58), "STEP 02 · AUTO CLEAN & DEDUPE"),
        (0.70, 0.98, (1279, 288, 1833, 749), (32, 137, 110), "STEP 03 · 15-MIN GO-LIVE"),
    ],
    "Slide8.png": [
        (0.08, 0.38, (86, 288, 641, 929), (26, 26, 80), "CBSE · ICSE · STATE BOARDS"),
        (0.38, 0.68, (682, 288, 1237, 929), (235, 139, 58), "NEET · JEE · CET TEST-PREP"),
        (0.68, 0.98, (1279, 288, 1833, 929), (32, 137, 110), "COMMERCE · CA LECTURE PAYROLL"),
    ],
    "Slide9.png": [
        (0.10, 0.54, (682, 281, 1237, 590), (235, 139, 58), "PRO UNLIMITED · ₹24,999/YR | ₹69,999 PERP"),
        (0.54, 0.98, (86, 865, 1834, 962), (32, 137, 110), "SAVE ₹1.6L – ₹2.8L OVER 3 YEARS"),
    ],
    "Slide10.png": [
        (0.08, 0.48, (86, 281, 1834, 619), (235, 139, 58), "30-DAY EVALUATION + PA001-DEMO"),
        (0.48, 0.98, (86, 655, 1834, 965), (32, 137, 110), "CALL / WHATSAPP +91 9323 023 007"),
    ],
}

LANGUAGE_PACKS: dict[str, dict] = {
    "en": {
        "label": "English (Indian Broadcast)",
        "voices": ["en-IN-NeerjaNeural", "en-IN-NeerjaExpressiveNeural", "en-IN-PrabhatNeural", "en-US-AndrewNeural"],
        "rate": "-2%",
        "out_mp4": "PrathamOne_EduOS_Executive_Deck_Video_v1.207.0.mp4",
        "out_srt": "PrathamOne_EduOS_Executive_Deck_Video_v1.207.0.srt",
        "out_kit": "PrathamOne_EduOS_Executive_Deck_GoogleFlow_Kit_v1.207.0.md",
        "avatar_label": "PRATHAMONE ADVISOR",
        "segments": [
            {
                "slide": "Slide1.png",
                "title": "01 · Campus-First Operating System (v1.207.0)",
                "flow_prompt": "Subtle 3D push-in onto crisp executive title frame with warm orange rim glow and digital advisor callout.",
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
                "flow_prompt": "Animated emerald highlighter sweeping down the Campus PC sovereignty column vs Cloud risks.",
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
                "flow_prompt": "Step-by-step animated highlight across Host PC, Local Wi-Fi Router, and Unlimited Desks.",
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
                "flow_prompt": "Dual-row sweep across all 6 operational pillars: CRM, Academics, EduBoard, Exams, Finance, Security.",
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
                "flow_prompt": "Spotlight highlight on CodeX Configuration Studio alongside View-First lock and drawer cash control.",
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
                "flow_prompt": "Highlight security triad and DPDP Act 2023 on-premises protection callout.",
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
                "flow_prompt": "3-step sequential highlight across Upload Excel -> Smart Cleanse -> Instant Go-Live.",
                "vo": (
                    "Already maintaining batches in Excel spreadsheets or a legacy cloud CRM? "
                    "Simply upload your XLSX or CSV register. PrathamOne's smart parser validates ten-digit Indian mobile numbers, "
                    "detects duplicate entries, and converts pending fee installments in fifteen minutes with complimentary engineering review."
                ),
            },
            {
                "slide": "Slide8.png",
                "title": "08 · Foundation, NEET/JEE & Commerce Fit",
                "flow_prompt": "Sequential segment highlights for CBSE/ICSE, NEET/JEE rank engine, and Commerce/CA payroll.",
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
                "flow_prompt": "Highlighter focus on Professional Institute Unlimited card and Save ₹1.6L–₹2.8L row.",
                "vo": (
                    "Best of all, pay zero per-student cloud tax. Starter Campus is 14,999 rupees per year for up to 250 students, "
                    "or 39,999 perpetual. Professional Unlimited, including a 3-Year Rate Lock and full pro-rata upgrade credit, "
                    "is 24,999 rupees per year or 69,999 perpetual, saving 1.5 to 2.4 Lakh rupees over three years."
                ),
            },
            {
                "slide": "Slide10.png",
                "title": "10 · 48-Hour Go-Live & Wi-Fi-Off Demo (+91 9323 023 007)",
                "flow_prompt": "Spotlight glow over 48-hour checklist and live +91 9323 023 007 demo booking panel.",
                "vo": (
                    "Get started in 48 hours with our free 30-day offline evaluation and safe PA001-DEMO training sandbox. "
                    "Download directly from prathamone.com, or call and WhatsApp 9323 023 007 for a live 15-minute Wi-Fi-off walkthrough. "
                    "PrathamOne EduOS: Coaching Management, Simplified."
                ),
            },
        ],
    },
    "hinglish": {
        "label": "Hinglish (Coaching Director Edition)",
        "voices": ["hi-IN-MadhurNeural", "hi-IN-SwaraNeural", "en-IN-NeerjaExpressiveNeural"],
        "rate": "-1%",
        "out_mp4": "PrathamOne_EduOS_Executive_Deck_Video_Hinglish_v1.207.0.mp4",
        "out_srt": "PrathamOne_EduOS_Executive_Deck_Video_Hinglish_v1.207.0.srt",
        "out_kit": "PrathamOne_EduOS_Executive_Deck_GoogleFlow_Hinglish_Kit_v1.207.0.md",
        "avatar_label": "PRATHAMONE HINGLISH",
        "segments": [
            {
                "slide": "Slide1.png",
                "title": "01 · Aapka Campus, Aapka Control (v1.207.0)",
                "flow_prompt": "Executive Hindi-English opener: Campus-First OS intro with animated presenter avatar and warm orange glow.",
                "vo": (
                    "Namaskar Coaching Directors! Institute chalane ka matlab yeh nahi ki aap apne sabse keemti student leads aur fees records kisi baahar ke cloud vendor ke server par rakh dein. "
                    "Miliye PrathamOne EduOS version 1.207.0 se — India ka pehla Campus-First Operating System, jo 100 percent aapke apne campus PC par chalta hai."
                ),
            },
            {
                "slide": "Slide2.png",
                "title": "02 · Cloud Risk vs Apne PC Ki Suraksha",
                "flow_prompt": "Green animated highlighter sliding over the Campus PC advantages column against cloud vendor lock-in.",
                "vo": (
                    "Zara sochiye, aam cloud software mein kya dikkat aati hai? "
                    "Aapki enquiries kisi third-party server par rehti hain, staff Excel sheet export karke phone numbers le ja sakta hai, "
                    "aur internet band hote hi reception billing ruk jaati hai. "
                    "PrathamOne EduOS mein aapka poora data hamesha ke liye aapke apne Windows PC par safe rehta hai."
                ),
            },
            {
                "slide": "Slide3.png",
                "title": "03 · Ek Windows PC + Poora Campus Wi-Fi LAN",
                "flow_prompt": "Node highlights animating Host PC -> Local Router -> Counsellor & Cashier Desks with internet off.",
                "vo": (
                    "Sirf ek Windows PC aapke poore coaching centre ko aapke existing Wi-Fi router ke through 5 millisecond se kam speed par chala deta hai, bina internet ke bhi! "
                    "Counsellors, cashiers aur teachers apne laptops ya tablets par Chrome ya Edge se bina kisi extra per-user charge ke kaam kar sakte hain."
                ),
            },
            {
                "slide": "Slide4.png",
                "title": "04 · 33 Connected Modules — Ek Canonical System",
                "flow_prompt": "Animated sweep across Admissions CRM, Digital Library, EduBoard, QR Attendance, Exams, SmritiBooks.",
                "vo": (
                    "Ismein milte hain 33 connected modules, ek hi Single Source of Truth record par. "
                    "Nine-tab Admissions CRM aur offline Digital Library se lekar, interactive EduBoard classroom teaching, "
                    "QR attendance, negative marking exams aur SmritiBooks accounts tak — har department automatically sync rehta hai."
                ),
            },
            {
                "slide": "Slide5.png",
                "title": "05 · CodeX Privacy & Cash Counter Safety",
                "flow_prompt": "Glow highlight onto CodeX Configuration Studio + View-First lock + cash drawer audit.",
                "vo": (
                    "Kya aapko staff ke student numbers leak karne ya fees entries chhedne ka dar rehta hai? "
                    "PrathamOne ka CodeX Privacy Studio daily screens par phone numbers ko mask rakhta hai, jo sirf PIN se unlock hote hain. "
                    "Saath hi default View-First mode, 7-table delete lock aur daily cash drawer counting se cash fraud bilkul band ho jaata hai."
                ),
            },
            {
                "slide": "Slide6.png",
                "title": "06 · Encrypted .edu v3 Vaults & DPDP Safety",
                "flow_prompt": "Security badges and bottom DPDP Act bar glowing cleanly in emerald highlight.",
                "vo": (
                    "Har backup triple-key AES-256-GCM encryption ke saath aapki pen drive ya hard disk par .edu v3 vault mein save hota hai. "
                    "Saare executables Authenticode-signed hain, aur upgrade ke waqt automatic database snapshot banta hai — "
                    "yaani aapka institute by-design DPDP Act compliant rehta hai."
                ),
            },
            {
                "slide": "Slide7.png",
                "title": "07 · Purane Excel Se 15 Minute Mein Switch Karein",
                "flow_prompt": "Sequential highlight across 3 steps: Upload XLSX -> Auto Clean -> 1-Click Ledger Go-Live.",
                "vo": (
                    "Agar aapka data abhi Excel ya kisi purane software mein hai, toh ghabrane ki zaroorat nahi! "
                    "Bas apni XLSX ya CSV file upload kijiye. Hamara smart parser 10-digit mobile numbers verify karke, "
                    "duplicates hata kar, sirf 15 minute mein aapke pending fees aur batches live kar deta hai."
                ),
            },
            {
                "slide": "Slide8.png",
                "title": "08 · CBSE Boards, NEET/JEE & CA Institutes Ke Liye Perfect",
                "flow_prompt": "Sequential focus boxes across Board Foundation, NEET/JEE Rank Engine, and Commerce Faculty Payroll.",
                "vo": (
                    "Chahe aap Class 8 se 12 CBSE, ICSE aur State Boards chalate hon, "
                    "NEET aur JEE ki test-prep coaching jahan plus-4 minus-1 aur percentile ranking chahiye, "
                    "ya Commerce aur CA classes jahan per-lecture faculty payroll calculate karna ho — PrathamOne pehle din se ready milta hai."
                ),
            },
            {
                "slide": "Slide9.png",
                "title": "09 · Transparent Pricing & 3 Saal Mein ₹1.5L–₹2.4L Ki Bachat",
                "flow_prompt": "Highlight box around Professional ₹24,999/yr | ₹69,999 Perpetual and 3-Yr savings row.",
                "vo": (
                    "Sabse badi baat: har student par cloud ka kiraya dena band! "
                    "Starter Campus sirf 14,999 rupaye saalana 250 students tak, ya 39,999 perpetual. "
                    "Aur Professional Unlimited, 3-Year Price Lock ke saath, sirf 24,999 rupaye saalana ya 69,999 perpetual — "
                    "yaani 3 saal mein 1.5 se 2.4 Lakh rupaye ki seedhi bachat!"
                ),
            },
            {
                "slide": "Slide10.png",
                "title": "10 · 15-Minute Live Wi-Fi-Off Demo Book Karein",
                "flow_prompt": "Closing CTA glow over +91 9323 023 007 desk & prathamone.com download info.",
                "vo": (
                    "Aaj hi prathamone.com se 30-day offline evaluation aur PA001-DEMO training sandbox download karein. "
                    "Ya 9323 023 007 par call ya WhatsApp karke hamare engineer se live call par Wi-Fi band karwa kar 15 minute ka demo dekhein! "
                    "PrathamOne EduOS: Coaching Management, Simplified."
                ),
            },
        ],
    },
}


_FONT_CACHE: dict[tuple[int, bool], ImageFont.FreeTypeFont] = {}


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    key = (size, bold)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    for p in (
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ):
        if Path(p).exists():
            _FONT_CACHE[key] = ImageFont.truetype(p, size)
            return _FONT_CACHE[key]
    _FONT_CACHE[key] = ImageFont.load_default()
    return _FONT_CACHE[key]


def _export_slides_via_powerpoint() -> None:
    """Export all 10 slides of PrathamOne_EduOS_Executive_Deck_v1.207.0.pptx at 1920x1080 PNG."""
    SLIDES_DIR.mkdir(parents=True, exist_ok=True)
    needed = [SLIDES_DIR / f"Slide{i}.png" for i in range(1, 11)]
    if all(p.exists() and p.stat().st_size > 10000 and p.stat().st_mtime >= PPTX_PATH.stat().st_mtime for p in needed):
        print(f"[SLIDES] Using 10 up-to-date 1920x1080 PNG slides in {SLIDES_DIR}")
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


async def _tts_chapter(ffmpeg_exe: str, idx: int, text: str, voices: list[str], rate: str, tmp_dir: Path) -> tuple[Path, float]:
    """Synthesize speech cleanly via edge-tts and master to broadcast 48kHz -16 LUFS stereo WAV."""
    raw_mp3 = tmp_dir / f"vo_{idx:02d}.mp3"
    raw_sapi_wav = tmp_dir / f"vo_{idx:02d}_sapi.wav"
    out_wav = tmp_dir / f"vo_{idx:02d}.wav"
    audio_src: Path | None = None

    for v in voices:
        try:
            await asyncio.wait_for(edge_tts.Communicate(text, v, rate=rate).save(str(raw_mp3)), timeout=25.0)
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
        return out_wav, float(w.getnframes()) / float(w.getframerate())


def _read_wav_f32(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as w:
        ch = w.getnchannels()
        arr = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
        return arr.reshape(-1, 2) if ch == 2 else np.column_stack((arr, arr))


def _make_transition_chime(sr: int = 48000, dur: float = 0.42) -> np.ndarray:
    """Create a subtle warm two-tone glass bell transition swoosh stereo float32 buffer."""
    n = int(dur * sr)
    t = np.arange(n, dtype=np.float32) / sr
    env = np.exp(-t * 8.5) * np.minimum(1.0, t / 0.015)
    sig = (0.65 * np.sin(2.0 * np.pi * 587.33 * t) + 0.35 * np.sin(2.0 * np.pi * 880.0 * t)) * env * 0.14
    return np.column_stack((sig, sig)).astype(np.float32)


def _prebuild_avatar_sprites(radius: int, badge_text: str) -> dict[tuple[int, bool, int], Image.Image]:
    """Pre-render crisp vector SVG presenter sprites (10 mouth levels x 2 blink x 4 eq bars) for instant compositing."""
    w, h = radius * 2 + 44, radius * 2 + 48
    cx, cy = w // 2, radius + 12
    sprites: dict[tuple[int, bool, int], Image.Image] = {}
    font_badge = _load_font(11, bold=True)

    for m_step in range(8):
        mouth_open = m_step / 7.0
        for blink in (False, True):
            for eq_phase in range(4):
                img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
                draw = ImageDraw.Draw(img, "RGBA")
                r = radius

                draw.ellipse([cx - r - 4, cy - r - 4, cx + r + 4, cy + r + 4], fill=(26, 26, 80, 245), outline=(235, 139, 58, 245), width=4)
                draw.ellipse([cx - r + 4, cy - r + 4, cx + r - 4, cy + r - 4], fill=(241, 243, 252, 255))

                sh_y = cy + int(r * 0.36)
                draw.pieslice([cx - int(r * 0.86), sh_y - int(r * 0.15), cx + int(r * 0.86), cy + r + 24], 180, 360, fill=(26, 26, 80, 255))
                draw.polygon([(cx - 18, sh_y - 2), (cx + 18, sh_y - 2), (cx, sh_y + 34)], fill=(255, 255, 255, 255))
                draw.polygon([(cx - 6, sh_y + 2), (cx + 6, sh_y + 2), (cx + 9, sh_y + 42), (cx - 9, sh_y + 42)], fill=(235, 139, 58, 255))
                draw.rectangle([cx - 12, cy + 14, cx + 12, sh_y + 4], fill=(216, 162, 120, 255))

                hw, hh = int(r * 0.38), int(r * 0.44)
                hx1, hy1, hx2, hy2 = cx - hw, cy - hh - 4, cx + hw, cy + hh - 10
                draw.ellipse([hx1, hy1, hx2, hy2], fill=(232, 179, 138, 255))
                draw.pieslice([hx1 - 2, hy1 - 8, hx2 + 2, hy1 + int(hh * 0.82)], 175, 365, fill=(25, 27, 45, 255))

                ey = cy - 12
                for ex_off in (-14, 14):
                    ex = cx + ex_off
                    draw.rounded_rectangle([ex - 11, ey - 7, ex + 11, ey + 7], radius=3, outline=(17, 17, 60, 255), width=2)
                    if blink:
                        draw.line([ex - 6, ey, ex + 6, ey], fill=(28, 28, 48, 255), width=2)
                    else:
                        draw.ellipse([ex - 3, ey - 3, ex + 3, ey + 3], fill=(22, 24, 48, 255))
                        draw.ellipse([ex - 1, ey - 2, ex + 1, ey], fill=(255, 255, 255, 255))
                draw.line([cx - 3, ey - 1, cx + 3, ey - 1], fill=(17, 17, 60, 255), width=2)

                my = cy + 14
                m_h = max(2, int(2 + mouth_open * 11))
                m_w = int(9 + mouth_open * 4)
                if mouth_open > 0.14:
                    draw.rounded_rectangle([cx - m_w, my - m_h // 2, cx + m_w, my + m_h // 2], radius=4, fill=(140, 42, 48, 255), outline=(105, 28, 32, 255), width=1)
                    if mouth_open > 0.35:
                        draw.rectangle([cx - m_w + 3, my - m_h // 2 + 1, cx + m_w - 3, my - m_h // 2 + 3], fill=(255, 255, 255, 230))
                else:
                    draw.arc([cx - 10, my - 5, cx + 10, my + 5], 10, 170, fill=(120, 45, 48, 255), width=2)

                draw.ellipse([cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2], outline=(235, 139, 58, 255), width=4)

                pw, ph = 186, 26
                px0, py0 = cx - pw // 2, cy + r - 8
                draw.rounded_rectangle([px0, py0, px0 + pw, py0 + ph], radius=12, fill=(26, 26, 80, 245), outline=(235, 139, 58, 230), width=1)
                for bi in range(5):
                    bh = min(16, max(4, int(4 + (mouth_open * 10 + 3) * abs(math.sin((eq_phase + 1) * 0.9 + bi * 1.1)))))
                    bx = px0 + 10 + bi * 6
                    draw.rectangle([bx, py0 + ph // 2 - bh // 2, bx + 3, py0 + ph // 2 + bh // 2], fill=(235, 139, 58, 255))
                draw.text((px0 + 44, py0 + 6), badge_text[:20], font=font_badge, fill=(255, 255, 255, 255))
                sprites[(m_step, blink, eq_phase)] = img
    return sprites


def _render_language_cut(ffmpeg_exe: str, lang_key: str, cfg: dict) -> None:
    """Synthesize VO, mix auto-ducked BGM + chimes, render animated 1080p MP4, and emit SRT + Kit."""
    out_mp4 = COMMERCIAL_DIR / cfg["out_mp4"]
    out_srt = COMMERCIAL_DIR / cfg["out_srt"]
    out_kit = COMMERCIAL_DIR / cfg["out_kit"]
    segments = cfg["segments"]

    print(f"\n=================================================================")
    print(f"  RENDERING {cfg['label'].upper()} -> {out_mp4.name}")
    print(f"=================================================================")

    with tempfile.TemporaryDirectory(prefix=f"pratham_{lang_key}_") as td:
        tmp_dir = Path(td)

        async def _synth_all():
            res = []
            for idx, seg in enumerate(segments, start=1):
                wav_p, vo_dur = await _tts_chapter(ffmpeg_exe, idx, seg["vo"], cfg["voices"], cfg["rate"], tmp_dir)
                seg_dur = max(12.8, round(vo_dur + 1.5, 2))
                res.append((wav_p, vo_dur, seg_dur, seg))
                print(f"  [{lang_key}] Slide {idx:02d}: VO={vo_dur:.2f}s -> Segment={seg_dur:.2f}s")
            return res

        chapter_data = asyncio.run(_synth_all())
        total_dur = sum(item[2] for item in chapter_data)
        sr = 48000
        total_samples = int(math.ceil(total_dur * sr))

        # Build VO + Ducking Envelope + Transition Chimes
        vo_mix = np.zeros((total_samples, 2), dtype=np.float32)
        envelope = np.full(total_samples, 0.72, dtype=np.float32)  # Swell cleanly in silent gaps
        chime_buf = _make_transition_chime(sr)
        timings: list[tuple[float, float, dict[str, str]]] = []

        cursor_sec = 0.0
        for idx, (wav_p, vo_dur, seg_dur, seg) in enumerate(chapter_data):
            s_idx = int((cursor_sec + 0.55) * sr)
            vo_arr = _read_wav_f32(wav_p)
            e_idx = min(s_idx + len(vo_arr), total_samples)
            vo_mix[s_idx:e_idx] += vo_arr[: e_idx - s_idx] * 1.05
            envelope[max(0, s_idx - int(0.18 * sr)) : min(total_samples, e_idx + int(0.22 * sr))] = 0.22

            if idx > 0:
                c_start = int(cursor_sec * sr)
                c_end = min(c_start + len(chime_buf), total_samples)
                vo_mix[c_start:c_end] += chime_buf[: c_end - c_start]

            timings.append((cursor_sec, cursor_sec + seg_dur, seg))
            cursor_sec += seg_dur

        # Smooth 320ms cosine/boxcar ducking ramp
        win = int(0.32 * sr)
        envelope = np.convolve(envelope, np.ones(win, dtype=np.float32) / win, mode="same")

        # Tile genuine BGM track cleanly (assets/audio/bgm_master.wav)
        if BGM_PATH.exists():
            bgm_arr = _read_wav_f32(BGM_PATH)
            repeats = (total_samples // len(bgm_arr)) + 1
            bgm_full = np.tile(bgm_arr, (repeats, 1))[:total_samples] * 0.65
        else:
            t_arr = np.arange(total_samples, dtype=np.float32) / sr
            bgm_mono = 0.25 * np.sin(2.0 * np.pi * 196.0 * t_arr)
            bgm_full = np.column_stack((bgm_mono, bgm_mono))

        master_mix = vo_mix + bgm_full * envelope[:, None]
        fade_n = min(int(1.8 * sr), total_samples // 6)
        if fade_n > 0:
            master_mix[-fade_n:] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)[:, None]
        master_mix = np.clip(master_mix, -0.96, 0.96)

        master_wav = tmp_dir / "master_audio.wav"
        with wave.open(str(master_wav), "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(sr)
            w.writeframes((master_mix * 32767.0).astype(np.int16).tobytes())

        # Per-frame VO RMS envelope for SVG presenter mouth sync (at 30 fps)
        fps = 30
        samples_per_frame = sr // fps
        vo_mono = np.abs(vo_mix[:, 0])

        # Encode frames cleanly to temp_video.mp4, then interleave & mux via FFmpeg (-c:v copy -c:a aac +faststart)
        temp_vid = tmp_dir / "temp_video.mp4"
        out_c = av.open(str(temp_vid), mode="w")
        vs = out_c.add_stream("h264", rate=fps)
        vs.width, vs.height = 1920, 1080
        vs.pix_fmt = "yuv420p"
        vs.options = {"crf": "23", "preset": "veryfast", "profile": "high"}

        avatar_sprites = _prebuild_avatar_sprites(76, cfg["avatar_label"])
        callout_font = _load_font(15, bold=True)
        prev_last: Image.Image | None = None
        global_f = 0
        total_frames_all = sum(int(round(seg_dur * fps)) for _, _, seg_dur, _ in chapter_data)

        print(f"[VIDEO] Compositing {total_frames_all} frames ({total_dur:.2f}s @ {fps}fps) with Ken Burns + Highlighters + SVG Avatar...", flush=True)
        for s_idx_loop, (_, _, seg_dur, seg) in enumerate(chapter_data):
            slide_img = Image.open(SLIDES_DIR / seg["slide"]).convert("RGB")
            n_frames = int(round(seg_dur * fps))
            hi_list = SLIDE_HIGHLIGHTS.get(seg["slide"], [])

            big_w, big_h = 2016, 1134
            big_slide = slide_img.resize((big_w, big_h), Image.Resampling.BILINEAR)

            for f in range(n_frames):
                frac = f / max(1, n_frames - 1)
                t_global = global_f / fps

                zoom_t = 1.0 + 0.042 * (frac if s_idx_loop % 2 == 0 else (1.0 - frac))
                crop_w = int(1920 / zoom_t * (big_w / 1920))
                crop_h = int(1080 / zoom_t * (big_h / 1080))
                cx_off = (big_w - crop_w) // 2 + int(math.sin(frac * math.pi) * (10 if s_idx_loop % 2 == 0 else -10))
                cy_off = (big_h - crop_h) // 2
                cx_off = max(0, min(big_w - crop_w, cx_off))
                cy_off = max(0, min(big_h - crop_h, cy_off))

                rgb_img = big_slide.crop((cx_off, cy_off, cx_off + crop_w, cy_off + crop_h)).resize((1920, 1080), Image.Resampling.BILINEAR)
                rdraw = ImageDraw.Draw(rgb_img, "RGBA")

                for h_s, h_e, (hx1, hy1, hx2, hy2), col, label in hi_list:
                    if h_s <= frac <= h_e:
                        fade_h = min(1.0, (frac - h_s) / 0.06, (h_e - frac) / 0.06)
                        pulse = 0.55 + 0.45 * math.sin(t_global * 4.5)
                        alpha_fill = int(26 * fade_h * (0.7 + 0.3 * pulse))
                        alpha_line = int(225 * fade_h)
                        rdraw.rounded_rectangle([hx1, hy1, hx2, hy2], radius=16, fill=(col[0], col[1], col[2], alpha_fill), outline=(col[0], col[1], col[2], alpha_line), width=5)

                        bw = max(260, len(label) * 10 + 44)
                        bx1 = min(1900 - bw, hx1 + 14)
                        by1 = max(54, hy1 - 18)
                        pill_col = (180, 83, 9) if col == (235, 139, 58) else col
                        rdraw.rounded_rectangle([bx1, by1, bx1 + bw, by1 + 32], radius=16, fill=(pill_col[0], pill_col[1], pill_col[2], int(250 * fade_h)))
                        rdraw.text((bx1 + 16, by1 + 7), label, font=callout_font, fill=(255, 255, 255, int(255 * fade_h)))

                prog_w = int(1920 * min(1.0, global_f / max(1, total_frames_all - 1)))
                rdraw.rectangle([0, 1072, 1920, 1080], fill=(225, 227, 238, 220))
                rdraw.rectangle([0, 1072, prog_w, 1080], fill=(235, 139, 58, 255))

                s0 = global_f * samples_per_frame
                s1 = min(len(vo_mono), s0 + samples_per_frame)
                rms = float(np.sqrt(np.mean(vo_mono[s0:s1] ** 2))) if s1 > s0 else 0.0
                m_step = min(7, int(round(min(1.0, rms * 6.5) * 7)))
                blink = (t_global % 3.4) < 0.14
                eq_phase = int(t_global * 8) % 4
                bob = math.sin(t_global * 2.1) * 2.5

                sprite = avatar_sprites[(m_step, blink, eq_phase)]
                av_x, av_y = (1090, 152) if s_idx_loop == 0 else (1402, 148)
                rgb_img.paste(sprite, (av_x - sprite.width // 2, av_y - 88 + int(bob)), sprite)

                if s_idx_loop > 0 and f < 10 and prev_last is not None:
                    rgb_img = Image.blend(prev_last, rgb_img, f / 10.0)
                elif f >= n_frames - 1:
                    prev_last = rgb_img.copy()

                av_f = av.VideoFrame.from_image(rgb_img)
                for pkt in vs.encode(av_f):
                    out_c.mux(pkt)
                global_f += 1
                if global_f % 600 == 0:
                    print(f"  [{lang_key}] Encoded {global_f}/{total_frames_all} frames ({global_f * 100 // total_frames_all}%)...", flush=True)

        for pkt in vs.encode():
            out_c.mux(pkt)
        out_c.close()

        subprocess.run(
            [ffmpeg_exe, "-y", "-i", str(temp_vid), "-i", str(master_wav), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out_mp4)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    # Write synchronized SRT + Google Flow Kit
    def _fmt(sec: float) -> str:
        ms = int(round(max(0.0, sec) * 1000))
        hh, r = divmod(ms, 3600000)
        mm, r = divmod(r, 60000)
        ss, m = divmod(r, 1000)
        return f"{hh:02d}:{mm:02d}:{ss:02d},{m:03d}"

    srt_lines, kit_lines = [], [
        f"# PrathamOne EduOS v1.207.0 — Google Flow Video Kit ({cfg['label']})",
        "",
        f"**Rendered Studio Video:** `docs/assets/commercial/{out_mp4.name}` (`{total_dur:.1f}s` / `{total_dur / 60:.2f} min`)",
        f"**Music Track:** `assets/audio/bgm_master.wav` with `-22 dB` auto-ducking & slide transition chimes",
        f"**Visual Overlays:** Animated slide highlighters, kinetic callout pills & voice-synced Vector Presenter Avatar",
        f"**Subtitles:** `docs/assets/commercial/{out_srt.name}`",
        "",
        "## Scene Timeline & Script",
        "",
    ]
    for idx, (ts, te, seg) in enumerate(timings, start=1):
        srt_lines.extend([str(idx), f"{_fmt(ts)} --> {_fmt(te)}", seg["vo"], ""])
        kit_lines.extend([f"### Scene {idx:02d} — {seg['title']} (`{ts:.1f}s` -> `{te:.1f}s`)", f"- **Asset:** `{seg['slide']}`", f"- **Flow Prompt:** {seg['flow_prompt']}", f"> {seg['vo']}", ""])

    out_srt.write_text("\n".join(srt_lines), encoding="utf-8")
    out_kit.write_text("\n".join(kit_lines), encoding="utf-8")
    print(f"[DONE] {out_mp4} | {total_dur:.2f}s ({total_dur/60:.2f} min) | {out_mp4.stat().st_size} bytes")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--lang", choices=["en", "hinglish", "all"], default="all")
    args = parser.parse_args()

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    _export_slides_via_powerpoint()

    targets = ["en", "hinglish"] if args.lang == "all" else [args.lang]
    for lk in targets:
        _render_language_cut(ffmpeg_exe, lk, LANGUAGE_PACKS[lk])


if __name__ == "__main__":
    main()
