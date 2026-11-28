#!/usr/bin/env python3
"""Transform studio-crisp AI audio/video into realistic filmed-on-phone UGC audio."""

import argparse
import os
import subprocess
import tempfile
import wave
import numpy as np


SCENE_PRESETS = {
    "car": {
        "hpf": 165,
        "lpf": 8200,
        "mid_freq": 1350,
        "mid_q": 1.2,
        "mid_gain": 2.5,
        "echo_delays": "14|28",
        "echo_decays": "0.14|0.07",
        "noise_color": "brown",
        "noise_hpf": 90,
        "noise_lpf": 1400,
        "noise_db": -34.0,
    },
    "room": {
        "hpf": 145,
        "lpf": 8800,
        "mid_freq": 1600,
        "mid_q": 1.3,
        "mid_gain": 2.2,
        "echo_delays": "22|48",
        "echo_decays": "0.16|0.08",
        "noise_color": "pink",
        "noise_hpf": 120,
        "noise_lpf": 3200,
        "noise_db": -38.0,
    },
    "tile": {
        "hpf": 160,
        "lpf": 8500,
        "mid_freq": 1400,
        "mid_q": 1.1,
        "mid_gain": 2.5,
        "echo_delays": "35|55",
        "echo_decays": "0.18|0.08",
        "noise_color": "pink",
        "noise_hpf": 110,
        "noise_lpf": 2600,
        "noise_db": -38.0,
    },
    "outdoor": {
        "hpf": 175,
        "lpf": 9200,
        "mid_freq": 1800,
        "mid_q": 1.2,
        "mid_gain": 2.0,
        "echo_delays": "12",
        "echo_decays": "0.06",
        "noise_color": "pink",
        "noise_hpf": 150,
        "noise_lpf": 4500,
        "noise_db": -32.0,
    },
    "tripod": {
        "hpf": 180,
        "lpf": 7000,
        "mid_freq": 1000,
        "mid_q": 1.0,
        "mid_gain": 2.0,
        "echo_delays": "40|70",
        "echo_decays": "0.22|0.12",
        "noise_color": "pink",
        "noise_hpf": 100,
        "noise_lpf": 2400,
        "noise_db": -36.0,
    },
}

INTENSITY_MODS = {
    "subtle": {"lpf_mult": 1.12, "mid_mult": 0.7, "noise_offset": -4.0, "sat": False, "bitrate": "128k"},
    "standard": {"lpf_mult": 1.0, "mid_mult": 1.0, "noise_offset": 0.0, "sat": True, "bitrate": "128k"},
    "heavy": {"lpf_mult": 0.88, "mid_mult": 1.3, "noise_offset": 3.0, "sat": True, "bitrate": "96k"},
}


def has_video_stream(path: str) -> bool:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_type", "-of", "csv=p=0", path]
    ).decode().strip()
    return bool(out)


def get_duration(path: str) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]
    ).decode().strip()
    return float(out)


def analyze_audio(path: str) -> dict:
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp_wav = tmp.name
    try:
        subprocess.check_call(
            ["ffmpeg", "-y", "-i", path, "-vn", "-ac", "1", "-ar", "44100", tmp_wav],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        with wave.open(tmp_wav, "rb") as w:
            sr = w.getframerate()
            raw = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
        spec = np.abs(np.fft.rfft(raw))
        freqs = np.fft.rfftfreq(len(raw), 1 / sr)
        power = spec ** 2
        total = power.sum() + 1e-12

        def band_pct(lo, hi):
            return 100.0 * power[(freqs >= lo) & (freqs < hi)].sum() / total

        rms_db = 20.0 * np.log10(np.sqrt(np.mean(raw ** 2)) + 1e-9)
        peak_db = 20.0 * np.log10(np.max(np.abs(raw)) + 1e-9)
        return {
            "low_under_250": band_pct(0, 250),
            "mid_250_2500": band_pct(250, 2500),
            "presence_2500_6000": band_pct(2500, 6000),
            "air_over_6000": band_pct(6000, 22050),
            "rms_db": rms_db,
            "peak_db": peak_db,
        }
    finally:
        if os.path.exists(tmp_wav):
            os.remove(tmp_wav)


def build_filter_complex(scene: str, intensity: str, duration: float, use_custom_tone: bool) -> str:
    p = SCENE_PRESETS[scene]
    m = INTENSITY_MODS[intensity]

    lpf = int(p["lpf"] * m["lpf_mult"])
    mid_gain = round(p["mid_gain"] * m["mid_mult"], 2)
    noise_db = round(p["noise_db"] + m["noise_offset"], 1)

    voice_chain = [
        f"highpass=f={p['hpf']}",
        f"lowpass=f={lpf}",
        f"equalizer=f={p['mid_freq']}:t=q:w={p['mid_q']}:g={mid_gain}",
        f"aecho=0.85:0.88:{p['echo_delays']}:{p['echo_decays']}",
    ]
    if m["sat"]:
        voice_chain.append("asoftclip=type=tanh:threshold=0.85:output=0.95")

    voice_str = ",".join(voice_chain)

    if use_custom_tone:
        tone_str = f"[1:a]aloop=loop=-1:size=2e+09,atrim=0:{duration:.3f},volume={noise_db}dB[amb]"
    else:
        tone_str = (
            f"anoisesrc=d={duration:.3f}:c={p['noise_color']}:r=44100:a=0.5,"
            f"highpass=f={p['noise_hpf']},lowpass=f={p['noise_lpf']},volume={noise_db}dB[amb]"
        )

    bus_chain = (
        "[v][amb]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
        "acompressor=threshold=-18dB:ratio=3.5:attack=8:release=80:makeup=1.5,"
        "alimiter=limit=0.92:attack=5:release=50[aout]"
    )

    return f"[0:a]{voice_str}[v];{tone_str};{bus_chain}"


def main():
    parser = argparse.ArgumentParser(description="Convert studio-crisp AI audio into filmed-on-phone UGC audio.")
    parser.add_argument("--input", required=True, help="Input video or audio file path")
    parser.add_argument("--output", required=True, help="Output file path")
    parser.add_argument("--scene", choices=list(SCENE_PRESETS.keys()), default="car", help="Acoustic scene preset")
    parser.add_argument("--intensity", choices=list(INTENSITY_MODS.keys()), default="standard", help="Effect intensity")
    parser.add_argument("--room-tone", default=None, help="Optional real ambient/room-tone audio file to mix underneath")
    parser.add_argument("--bitrate", default=None, help="Override AAC bitrate (e.g. 128k or 96k)")
    parser.add_argument("--dry-run", action="store_true", help="Print FFmpeg command without executing")
    args = parser.parse_args()

    duration = get_duration(args.input)
    is_video = has_video_stream(args.input)
    bitrate = args.bitrate or INTENSITY_MODS[args.intensity]["bitrate"]
    filter_complex = build_filter_complex(args.scene, args.intensity, duration, bool(args.room_tone))

    cmd = ["ffmpeg", "-y", "-i", args.input]
    if args.room_tone:
        cmd += ["-i", args.room_tone]
    cmd += ["-filter_complex", filter_complex]

    if is_video:
        cmd += ["-map", "0:v:0", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", bitrate, "-shortest"]
    else:
        cmd += ["-map", "[aout]", "-c:a", "aac", "-b:a", bitrate]
    cmd.append(args.output)

    if args.dry_run:
        print(" ".join(cmd))
        return

    before = analyze_audio(args.input)
    subprocess.check_call(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    after = analyze_audio(args.output)

    print(f"Processed: {args.output} (scene={args.scene}, intensity={args.intensity}, bitrate={bitrate})")
    print(
        f"Before -> Low(<250Hz): {before['low_under_250']:.2f}% | Mid(250-2.5k): {before['mid_250_2500']:.2f}% "
        f"| Air(>6k): {before['air_over_6000']:.2f}% | RMS: {before['rms_db']:.1f} dB | Peak: {before['peak_db']:.1f} dB"
    )
    print(
        f"After  -> Low(<250Hz): {after['low_under_250']:.2f}% | Mid(250-2.5k): {after['mid_250_2500']:.2f}% "
        f"| Air(>6k): {after['air_over_6000']:.2f}% | RMS: {after['rms_db']:.1f} dB | Peak: {after['peak_db']:.1f} dB"
    )


if __name__ == "__main__":
    main()
