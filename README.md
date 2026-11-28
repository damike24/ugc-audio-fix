# ugc-audio-fix

An open Agent Skill that transforms studio-crisp AI video and voiceover audio (Omni, Kling, Veo, HeyGen, ElevenLabs) into realistic, filmed-on-a-phone UGC audio.

## Install

```bash
npx skills add damike24/ugc-audio-fix
```

## What It Does

- **Automated Processing (`scripts/phone_audio_fix.py`)**: Applies a 5-step smartphone acoustic chain (phone-mic EQ, tight early reflections, continuous scene-matched room tone, combined-bus AGC compression, and light AAC texture) without re-encoding video (`-c:v copy`).
- **5 Scene Presets**: `car`, `room`, `tile`, `outdoor`, and `tripod`, with `subtle`, `standard`, and `heavy` intensity modes.
- **Copy-Paste FFmpeg & Editor Presets**: Ready-to-run commands plus manual settings for CapCut, Audacity, DaVinci Resolve, and Premiere Pro.

## Requirements (for automated script)

- Python 3 + `numpy`
- `ffmpeg` / `ffprobe`

## License

MIT
