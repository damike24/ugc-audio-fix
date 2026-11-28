---
name: ugc-audio-fix
description: Transform studio-crisp AI video or voiceover audio (such as Omni, Kling, Veo, HeyGen, or ElevenLabs TTS clips) into realistic, filmed-on-a-phone UGC audio matching real smartphone acoustics. Use whenever the user asks to fix AI audio, make Omni audio sound real or like Seedance, remove the studio or podcast sound from an AI video, process uploaded videos or voiceovers with phone-mic realism and room tone, match raw camera-mic acoustics of a reference clip, generate FFmpeg phone-mic commands, or get CapCut, Audacity, Premiere Pro, or DaVinci Resolve presets.
---

# UGC Audio Fix

Turn overly clean, studio-quality AI voices into believable smartphone-recorded UGC audio. Real phone mics concentrate over 84% of vocal energy between 250 Hz and 2.5 kHz, roll off deep studio bass and airy highs, capture tight physical-space reflections, and maintain a continuous ambient noise floor shaped by automatic gain control.

## When to Use

- The user uploads an AI-generated video (such as Omni, Kling, Veo, or HeyGen) or TTS voiceover that sounds too crisp, studio-recorded, or obviously AI.
- The user asks to make AI audio sound filmed on an iPhone or smartphone, recorded in a car/room/outdoors, or closer to Seedance-style natural audio.
- The user provides a reference clip with natural camera audio and wants another clip matched to that acoustic profile.
- The user asks for ready-to-run FFmpeg commands or manual editor presets (CapCut, Audacity, DaVinci Resolve, Premiere Pro).

## Workflow

### 1. Identify the Scene, Reference, and Output Mode

Inspect the uploaded video or prompt to identify:

- **Physical space**: Car cabin (`car`, default), bedroom/desk (`room`), kitchen/bathroom/tile (`tile`), outdoor/walking (`outdoor`), or distant tripod 4+ ft (`tripod`).
- **Reference clip (if provided)**: Note the reference clip's room tightness, brightness, and ambient floor so you can tune intensity (`subtle`, `standard`, `heavy`) toward it.
- **Output mode**: If the user uploaded a video or audio file to fix, process it directly using the bundled script. If they asked for commands or editor steps instead (or in addition), provide the FFmpeg command or editor preset below.

### 2. Scene Preset Targets

| Scene (`--scene`) | High-Pass | Low-Pass | Midrange Boost | Reflections (`aecho`) | Ambient Floor |
| --- | --- | --- | --- | --- | --- |
| **Car Cabin (`car`, default)** | 165 Hz | 8200 Hz | 1350 Hz, +2.5 dB, Q 1.2 | `14|28` ms (`0.14|0.07`) | Brown cabin rumble (-34 dB) |
| **Bedroom / Desk (`room`)** | 145 Hz | 8800 Hz | 1600 Hz, +2.2 dB, Q 1.3 | `22|48` ms (`0.16|0.08`) | Soft pink room air (-38 dB) |
| **Kitchen / Bath / Tile (`tile`)** | 160 Hz | 8500 Hz | 1400 Hz, +2.5 dB, Q 1.1 | `35|55` ms (`0.18|0.08`) | Subtle indoor air (-38 dB) |
| **Outdoor / Walking (`outdoor`)** | 175 Hz | 9200 Hz | 1800 Hz, +2.0 dB, Q 1.2 | `12` ms (`0.06`) | Filtered street/breeze (-32 dB) |
| **Distant Tripod 4+ ft (`tripod`)** | 180 Hz | 7000 Hz | 1000 Hz, +2.0 dB, Q 1.0 | `40|70` ms (`0.22|0.12`) | Room air (-36 dB) |

### 3. Automated Processing (Uploaded Videos or Audio)

Run the bundled script `scripts/phone_audio_fix.py`. It preserves the original video stream with `-c:v copy` (no video re-encoding or lip-sync drift) and applies the full 5-step chain: phone-mic EQ, tight early reflections, continuous scene-matched room tone, combined-bus smartphone AGC compression, and light social-media saturation/AAC texture.

```bash
python3 scripts/phone_audio_fix.py \
  --input "/path/to/input.mp4" \
  --output "/path/to/output_filmed.mp4" \
  --scene car \
  --intensity standard
```

Optional flags:

- `--intensity subtle|standard|heavy`: Adjusts low-pass roll-off, midrange presence, noise floor, and saturation (default `standard`).
- `--room-tone /path/to/ambient.wav`: Mixes a real recorded ambient file instead of synthesized room tone.
- `--bitrate 96k`: Overrides output AAC bitrate (default `128k`, `96k` on `heavy`).
- `--dry-run`: Prints the generated FFmpeg command without executing it.

### 4. Ready-to-Run Copy-Paste FFmpeg Commands

When the user wants a standalone command for local or batch use, provide one default matched to their scene.

#### Default: One-Command Fix With Synthetic Room Tone (Car Cabin)

```bash
ffmpeg -i input.mp4 -f lavfi -i "anoisesrc=color=brown:amplitude=0.008" -filter_complex "[0:a]highpass=f=165,lowpass=f=8200,equalizer=f=1350:t=q:w=1.2:g=2.5,aecho=0.85:0.88:14|28:0.14|0.07[v];[1:a]highpass=f=90,lowpass=f=1400,volume=0.35[n];[v][n]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,acompressor=threshold=-18dB:ratio=3.5:attack=8:release=80:makeup=1.5[out]" -map 0:v -map "[out]" -c:v copy -c:a aac -b:a 128k output_filmed.mp4
```

#### With a Real Room-Tone File

```bash
ffmpeg -i input.mp4 -stream_loop -1 -i room_tone.wav -filter_complex "[0:a]highpass=f=165,lowpass=f=8200,equalizer=f=1350:t=q:w=1.2:g=2.5,aecho=0.85:0.88:14|28:0.14|0.07[v];[1:a]volume=-34dB[n];[v][n]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,acompressor=threshold=-18dB:ratio=3.5:attack=8:release=80:makeup=1.5[out]" -map 0:v -map "[out]" -c:v copy -c:a aac -b:a 128k output_filmed.mp4
```

#### Clean Voice-Only Version (When Adding Ambience in an Editor Later)

```bash
ffmpeg -i input.mp4 -af "highpass=f=165,lowpass=f=8200,equalizer=f=1350:t=q:w=1.2:g=2.5,aecho=0.85:0.88:14|28:0.14|0.07,acompressor=threshold=-18dB:ratio=3.5:attack=8:release=80" -c:v copy -c:a aac -b:a 128k output_filmed.mp4
```

### 5. Manual Editor Presets (CapCut, Audacity, DaVinci Resolve, Premiere Pro)

When the user prefers editing manually, provide these 5 stages:

1. **Phone-Mic EQ**: High-pass at 145 to 180 Hz, low-pass at 7.5 to 9 kHz, plus +2 to +3 dB around 1.0 to 1.8 kHz.
2. **Tight Room Reverb**: Small Room or Car Interior preset, decay 0.15 to 0.30s, 8% to 15% wet. Avoid Hall or Plate reverbs.
3. **Continuous Room Tone**: Place a matching ambient track under the entire clip at -32 dB to -40 dB so pauses never hit dead silence.
4. **Phone Auto-Gain Compression**: Compress the combined voice + room tone bus at 3:1 to 4:1 ratio, fast attack (5 to 10 ms), 2 to 4 dB gain reduction so room tone subtly breathes up during pauses.
5. **Social-Media Texture**: Optional gentle saturation (5% to 10%) and export at 96 to 128 kbps AAC.

### 6. Verify Before Delivering

Confirm the result passes both spectral checks (printed by `phone_audio_fix.py`) and ear-test checks:

- **Sub/Low (<250 Hz)**: Under 5% total energy (no studio boom).
- **Midrange (250 Hz - 2.5 kHz)**: 70% to 88% of total energy (natural phone-mic body).
- **High Air (>6 kHz)**: Under 4% total energy (no crisp AI sibilance).
- **Headroom**: Peak stays below -0.5 dBFS with no clipping.
- **No dead silence**: Pauses hold a steady, subtle background floor blended into the scene.

If the output still sounds too crisp or slightly muffled, re-run with `--intensity heavy` or `--intensity subtle`.

## Gotchas

- **Never re-encode the video stream**: Always keep `-c:v copy` so video quality and lip-sync stay untouched.
- **Compress voice and room tone together**: Compressing before mixing room tone misses the signature phone AGC effect where ambience rises subtly between words.
- **Never run "Enhance Voice", heavy AI denoise, or aggressive de-essers afterward**: Those filters restore the exact sterile studio sheen you are removing.
- **Watch out for baked-in background music**: Processing a mixed speech+music track makes the music sound thin and boxy. Process the clean voice stem first, then layer music underneath.
- **Avoid long reverbs and loud noise**: Decay above 0.35s or wet mix over 20% sounds echoey; `anoisesrc` gets loud fast, so always keep synthetic room tone around -32 to -40 dB.
- **Cross-platform quoting**: Keep double quotes around the entire `-filter_complex` string so FFmpeg commands paste cleanly on macOS, Linux, PowerShell, and CMD.
