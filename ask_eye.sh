#!/bin/bash
# Voice input from a Mac mic -> whisper.cpp speech-to-text -> SSH the question
# to the Pi, which looks, thinks, and answers out loud.
#
# Setup (on the Mac):
#   brew install ffmpeg whisper-cpp
#   curl -L https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.en.bin -o ~/ggml-base.en.bin
#   # set up passwordless SSH to the Pi:
#   #   ssh-keygen -t ed25519 -N "" -f ~/.ssh/id_ed25519   (if you don't have a key)
#   #   ssh-copy-id petrpi@YOUR_PI_IP
#   # then edit PI below and: chmod +x ask_eye.sh

PI=petrpi@YOUR_PI_IP                 # <-- change to your Pi's user@IP
MODEL=~/ggml-base.en.bin
SECS=4                               # how long to listen

echo "Listening for $SECS seconds... speak now!"
ffmpeg -f avfoundation -i ":0" -t $SECS -ar 16000 -ac 1 -y /tmp/q.wav -loglevel error
whisper-cli -m "$MODEL" -f /tmp/q.wav -nt -otxt -of /tmp/q 2>/dev/null
Q=$(tr -d '\n' < /tmp/q.txt | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')
echo "You asked: $Q"
[ -z "$Q" ] && { echo "Didn't catch anything."; exit 1; }
echo "Asking the Pi (it will answer out loud)..."
ssh "$PI" "python3 ~/talking_eye.py \"$Q\""
