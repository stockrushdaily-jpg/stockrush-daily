# Shared setup for run_daily.sh / run_teach.sh (sourced). Safe to run every time; skips what's already there.
HERE="${HERE:-$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)}"
if ! fc-list | grep -qi "Inter Display" || ! fc-list | grep -qi "Noto Color Emoji" || ! command -v ffmpeg >/dev/null; then
  sudo apt-get update -qq && sudo apt-get install -y -qq fonts-inter fonts-noto-color-emoji ffmpeg >/dev/null
fi
if ! python3 -c "import kokoro_onnx, soundfile, PIL, numpy" 2>/dev/null; then
  python3 -m pip install -q kokoro-onnx soundfile pillow numpy 2>/dev/null \
    || python3 -m pip install -q --break-system-packages kokoro-onnx soundfile pillow numpy
fi
export KOKORO_DIR="${KOKORO_DIR:-$HERE/models}"; mkdir -p "$KOKORO_DIR"
REL=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
for f in kokoro-v1.0.onnx voices-v1.0.bin; do
  [ -s "$KOKORO_DIR/$f" ] || curl -fsSL --retry 3 -o "$KOKORO_DIR/$f" "$REL/$f"
done
