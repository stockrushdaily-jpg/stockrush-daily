# Sourced before rendering stock Reels in the @techinterview.daily look: voice model + Python packages (pipeline/setup.sh)
# plus the Charter (xfonts-scalable) and Liberation serif fonts the look uses.
source "$(dirname "${BASH_SOURCE[0]}")/../pipeline/setup.sh"
if [ ! -f /usr/share/fonts/X11/Type1/c0632bt_.pfb ] || [ ! -f /usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf ]; then
  sudo apt-get install -y -qq xfonts-scalable fonts-liberation >/dev/null
fi
