# Talking Eye 👁️🔊

A fully **offline**, AI-powered "talking eye" running on a Raspberry Pi 5. Point it at a scene and it **sees** (in color *and* depth), **understands** what it's looking at in plain language, optionally **listens** to your spoken question, and **answers out loud** — with no cloud, no internet, and no API keys. The entire vision-language model runs on the Pi's own CPU.

Built in an afternoon at a maker lab. The hard part wasn't the AI — it was the plumbing. The gotchas I hit are documented below so you don't lose the same hours.

## What it does

- **Reads distance** to whatever it's looking at (depth camera) — `depth_test.py`
- **Real-time narration** of movement + distance + direction ("you are moving a lot, about 80 centimeters away, coming closer") — `watch.py`
- **Describes the scene** with a vision-language model and speaks it ("a classroom with two young men at laptops, one wearing glasses…") — `talking_eye.py`
- **Voice questions** from a Mac mic → speech-to-text → the Pi answers out loud — `ask_eye.sh`

## Architecture

```
            ┌─────────────── Raspberry Pi 5 (offline) ───────────────┐
Mac mic ──▶ │  RealSense D455 ──▶ RGB + depth                         │
(Whisper)   │       │                                                 │
   │  text  │       ▼                                                 │
   └───SSH─▶│   Moondream (Ollama, 4-bit, CPU) ──▶ answer + distance  │
            │                                          │              │
            │                          espeak-ng ──▶ pw-play ──▶ 🔊 JBL │
            └─────────────────────────────────────────────────────────┘
```

- **Eye:** Intel RealSense **D455** (stereo depth + RGB) via `librealsense`/`pyrealsense2`
- **Brain:** **Moondream2** (1.8B, 4-bit) served by **Ollama**, running on the Pi 5 CPU (~15–30 s per description)
- **Ears (optional):** Mac microphone + **whisper.cpp** speech-to-text, question sent to the Pi over SSH
- **Mouth:** **espeak-ng** → **PipeWire `pw-play`** → JBL Bluetooth speaker

## Hardware

- Raspberry Pi 5 (4 GB), 64-bit Raspberry Pi OS (Debian 13 *trixie*), microSD (boot from a real SD card — USB sticks are flaky to boot)
- Official 27 W USB-C power supply + active cooling
- Intel RealSense D455 depth camera, data-rated USB-C cable into a **blue USB 3.0** port
- A Bluetooth speaker (JBL Charge here)
- A Mac (or any machine with a mic) for the optional voice input

## Setup (outline)

**On the Pi — camera driver (`librealsense`):**
```bash
sudo apt install -y git cmake build-essential pkg-config libssl-dev \
  libusb-1.0-0-dev libudev-dev libgtk-3-dev libglfw3-dev libgl1-mesa-dev \
  libglu1-mesa-dev python3-dev python3-pip python3-numpy python3-pil espeak-ng
git clone https://github.com/IntelRealSense/librealsense.git && cd librealsense
./scripts/setup_udev_rules.sh
mkdir build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release -DBUILD_PYTHON_BINDINGS=true \
  -DBUILD_GRAPHICAL_EXAMPLES=true -DFORCE_RSUSB_BACKEND=true \
  -DPYTHON_EXECUTABLE=$(which python3)
make -j2 && sudo make install && sudo ldconfig
```

**On the Pi — the brain (Ollama + Moondream):**
```bash
# grab the latest ARM64 build from https://github.com/ollama/ollama/releases
curl -L https://github.com/ollama/ollama/releases/download/v0.30.8/ollama-linux-arm64.tar.zst -o ollama.tar.zst
sudo tar --zstd -C /usr -xf ollama.tar.zst
ollama serve > /tmp/ollama.log 2>&1 &
ollama pull moondream
```

**Run it:**
```bash
python3 talking_eye.py "Describe what you see."
python3 watch.py          # real-time depth narrator
```

**Optional voice input (on the Mac):**
```bash
brew install ffmpeg whisper-cpp
curl -L https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.en.bin -o ~/ggml-base.en.bin
# edit PI=petrpi@YOUR_PI_IP in ask_eye.sh, set up passwordless SSH, then:
./ask_eye.sh             # speak a question, the Pi answers out loud
```

## Gotchas (the hours I lost, so you don't)

- **Boot from a real microSD, not a USB stick.** A USB stick gave a solid-green stuck LED and never booted. A microSD just worked.
- **Use a normal router, not a phone hotspot.** Hotspots break `.local` (mDNS) and often isolate clients, so you can't SSH in. Find the Pi's IP with `hostname -I`.
- **GCC 14 / `librealsense` compile error.** On Debian *trixie*, the bundled `zstd` fails with `implicit declaration of 'qsort_r'`. Fix: re-run cmake with `-DCMAKE_C_FLAGS="-D_GNU_SOURCE -Wno-implicit-function-declaration"`, then `make -j2` (resumes from where it failed).
- **Build with `-j2`** on a 4 GB Pi — `-j4` can run out of RAM and crash the link step.
- **Audio is PipeWire**, so use `wpctl` (not `pactl`). TTS path that actually reaches Bluetooth: `espeak-ng -w /tmp/say.wav` then **`pw-play`** (`speaker-test`/`aplay` didn't route to BT). Bluetooth swallows the first ~½ second, so the scripts lead with a throwaway word.
- **Moondream returns empty answers** on some phrasings (especially terse "how many…" questions — it emits an immediate stop token). `talking_eye.py` retries with a description prompt and falls back so it never speaks nothing. It's a *literal* VQA model — great at grounded visual questions, not at jokes or opinions.
- **Memory is the real constraint.** Moondream uses ~1.7 GB; close the desktop/Firefox to keep RAM free.

## Files

| File | Where | What |
|------|-------|------|
| `depth_test.py` | Pi | Print the distance to the center of view |
| `watch.py` | Pi | Real-time spoken narration of movement + distance |
| `talking_eye.py` | Pi | Capture RGB+depth → Moondream → speak the answer (takes a question as `argv[1]`) |
| `ask_eye.sh` | Mac | Record mic → whisper → SSH the question to the Pi |

## License

MIT — see [LICENSE](LICENSE).
