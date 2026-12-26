#!/usr/bin/env bash
# One-time setup for the FORMA content studio (Claude Code on macOS or Linux).
# Installs: the reanimate + video-making skills, a Python 3.11 env with the voice/vision/drawing
# tools, the fonts, and pre-downloads the speech models. Safe to re-run.
#
#   bash studio/setup.sh            # everything
#   STUDIO_SKIP_CHATTERBOX=1 bash studio/setup.sh   # skip the large Chatterbox/PyTorch install
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/.." && pwd)"
SKILLS="$HOME/.claude/skills"
VENV="${STUDIO_VENV:-$HOME/.venvs/studio}"
REANIMATE_COMMIT="3f7a55a2986a84ca2173e86ee9127eefe31d046d"   # pinned; reviewed 2026-11-21
FONT_DIR="$HOME/.local/share/fonts/studio"; [[ "$(uname)" == "Darwin" ]] && FONT_DIR="$HOME/Library/Fonts"

say() { printf "\n\033[1m▸ %s\033[0m\n" "$*"; }
need() { command -v "$1" >/dev/null || { echo "Missing: $1. $2"; exit 1; }; }

say "Checking prerequisites"
need git "Install Xcode Command Line Tools (macOS) or git."
need ffmpeg "macOS: brew install ffmpeg · Linux: apt-get install ffmpeg"
command -v bun >/dev/null || { echo "Installing bun…"; npm i -g bun; }
command -v uv >/dev/null || { echo "Installing uv…"; curl -LsSf https://astral.sh/uv/install.sh | sh; export PATH="$HOME/.local/bin:$PATH"; }

say "Skill: reanimate (pinned $REANIMATE_COMMIT)"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
git clone -q https://github.com/NiazMorshed2007/reanimate "$TMP/reanimate"
git -C "$TMP/reanimate" checkout -q "$REANIMATE_COMMIT"
mkdir -p "$SKILLS"; rm -rf "$SKILLS/reanimate"; cp -r "$TMP/reanimate/skills/reanimate" "$SKILLS/"
bash "$SKILLS/reanimate/scripts/setup.sh"

say "Skill: video-making"
mkdir -p "$SKILLS/video-making"; cp "$HERE/skills/video-making/SKILL.md" "$SKILLS/video-making/SKILL.md"

say "Python 3.11 env at $VENV"
uv venv -q --allow-existing --python 3.11 "$VENV"
# shellcheck disable=SC1091
source "$VENV/bin/activate"
# pkuseg (a Chatterbox dependency) needs numpy at build time but doesn't declare it.
uv pip install -q "numpy==1.26.4" "setuptools<81" wheel cython
uv pip install -q -r "$HERE/requirements.txt"
if [[ -z "${STUDIO_SKIP_CHATTERBOX:-}" ]]; then
  uv pip install -q --no-build-isolation "pkuseg==0.0.25"
  if [[ "$(uname)" == "Darwin" ]]; then
    uv pip install -q -r "$HERE/requirements-voice.txt"           # Apple Silicon uses MPS automatically
  else
    uv pip install -q --extra-index-url https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match \
      "torch==2.6.0+cpu" "torchaudio==2.6.0+cpu" -r "$HERE/requirements-voice.txt"
  fi
fi

say "Fonts → $FONT_DIR"
mkdir -p "$FONT_DIR"
B=https://raw.githubusercontent.com/google/fonts/main/ofl
for p in "playfairdisplay/PlayfairDisplay%5Bwght%5D.ttf" "playfairdisplay/PlayfairDisplay-Italic%5Bwght%5D.ttf" \
         "ibmplexmono/IBMPlexMono-Regular.ttf" "ibmplexmono/IBMPlexMono-Medium.ttf" "ibmplexmono/IBMPlexMono-SemiBold.ttf" \
         "syne/Syne%5Bwght%5D.ttf" "intertight/InterTight%5Bwght%5D.ttf" \
         "bowlbyone/BowlbyOne-Regular.ttf" "passionone/PassionOne-Regular.ttf" "passionone/PassionOne-Bold.ttf" \
         "modak/Modak-Regular.ttf" "yatraone/YatraOne-Regular.ttf" "anton/Anton-Regular.ttf" "rozhaone/RozhaOne-Regular.ttf" \
         "barlowcondensed/BarlowCondensed-SemiBold.ttf" "barlowcondensed/BarlowCondensed-MediumItalic.ttf" \
         "unbounded/Unbounded%5Bwght%5D.ttf" "outfit/Outfit%5Bwght%5D.ttf" "rubikmonoone/RubikMonoOne-Regular.ttf" "chango/Chango-Regular.ttf" \
         "shrikhand/Shrikhand-Regular.ttf" "archivoblack/ArchivoBlack-Regular.ttf" "abrilfatface/AbrilFatface-Regular.ttf" "bungee/Bungee-Regular.ttf" \
         "titanone/TitanOne-Regular.ttf" "delagothicone/DelaGothicOne-Regular.ttf" "righteous/Righteous-Regular.ttf" "../apache/ultra/Ultra-Regular.ttf" \
         "../apache/specialelite/SpecialElite-Regular.ttf" "../apache/permanentmarker/PermanentMarker-Regular.ttf" \
         "bagelfatone/BagelFatOne-Regular.ttf" "instrumentserif/InstrumentSerif-Italic.ttf" "spacemono/SpaceMono-Bold.ttf" "caveatbrush/CaveatBrush-Regular.ttf" "poppins/Poppins-SemiBold.ttf" \
         "limelight/Limelight-Regular.ttf" "yesevaone/YesevaOne-Regular.ttf" \
         "alfaslabone/AlfaSlabOne-Regular.ttf" "kanit/Kanit-SemiBold.ttf" "fjallaone/FjallaOne-Regular.ttf" \
         "bowlbyone/BowlbyOne-Regular.ttf" "poppins/Poppins-SemiBold.ttf" "courierprime/CourierPrime-Bold.ttf" \
         "labelleaurore/LaBelleAurore.ttf" "crimsontext/CrimsonText-SemiBold.ttf" "sairastencilone/SairaStencilOne-Regular.ttf" "sairaextracondensed/SairaExtraCondensed-ExtraBold.ttf"; do
  n="$(basename "$p" | sed 's/%5B/[/; s/%5D/]/')"
  [[ -f "$FONT_DIR/$n" ]] || curl -sfL "$B/$p" -o "$FONT_DIR/$n"
done
python "$HERE/tools/reel_fonts.py" "$FONT_DIR"
command -v fc-cache >/dev/null && fc-cache -f "$FONT_DIR" >/dev/null 2>&1 || true

say "Models (downloaded once, cached)"
python "$HERE/tools/fetch_models.py"

say "Self-test"
python "$HERE/tools/selftest.py"
echo
echo "Studio ready. Activate with: source $VENV/bin/activate"
# type for reels/im_fine.py
FINE="$HOME/.local/share/fonts/fine"; mkdir -p "$FINE"
for f in league-gothic:400:normal shrikhand:400:normal pinyon-script:400:normal yellowtail:400:normal inter-tight:300:normal instrument-serif:400:italic; do
  IFS=: read -r n w st <<< "$f"; curl -sfL -o "$FINE/$n-$st.ttf" "https://cdn.jsdelivr.net/fontsource/fonts/$n@latest/latin-$w-$st.ttf"
done
# film clips and type for reels/im_fine_film.py
MODELS="$HOME/.cache/forma-studio/models"; VED="$HOME/.local/share/fonts/ved"; mkdir -p "$MODELS" "$VED"
get() { [[ -s "$2" ]] || curl -sfL -o "$2" "$1"; }
get "https://github.com/PeterL1n/RobustVideoMatting/releases/download/v1.0.0/rvm_resnet50_fp32.onnx" "$MODELS/rvm_resnet50.onnx"                              # cuts a person out of moving video
get "https://huggingface.co/yuvraj108c/rife-onnx/resolve/main/rife49_ensemble_True_scale_1_sim.onnx" "$MODELS/rife49.onnx"                                     # in-between frames for slow motion
G=https://raw.githubusercontent.com/google/fonts/main/ofl; C=https://cdn.jsdelivr.net/fontsource/fonts
get "$G/anybody/Anybody%5Bwdth%2Cwght%5D.ttf" "$VED/anybody.ttf"; get "$G/anybody/Anybody-Italic%5Bwdth%2Cwght%5D.ttf" "$VED/anybody-i.ttf"; get "$G/archivo/Archivo%5Bwdth%2Cwght%5D.ttf" "$VED/archivo.ttf"
for f in fell:im-fell-english:normal fell-i:im-fell-english:italic monoton:monoton:normal caveat:caveat-brush:normal rozha:rozha-one:normal; do
  IFS=: read -r o n st <<< "$f"; get "$C/$n@latest/latin-400-$st.ttf" "$VED/$o.ttf"
done
# type for reels/stay_film.py: a grotesk for what the narrator says, a one-stroke hand (real pen paths) for what is written on the glass
STAY="$HOME/.local/share/fonts/stay"; mkdir -p "$STAY"
get "$G/familjengrotesk/FamiljenGrotesk%5Bwght%5D.ttf" "$STAY/familjen.ttf"; get "https://gitlab.com/oskay/svg-fonts/-/raw/master/fonts/EMS/EMSCasualHand.svg" "$STAY/EMSCasualHand.svg"
# type for reels/andar_film.py: a very tall caps for what he says, an old-style italic for what is sung
ANDAR="$HOME/.local/share/fonts/andar"; mkdir -p "$ANDAR"
get "$G/sixcaps/SixCaps.ttf" "$ANDAR/sixcaps.ttf"; get "$G/cormorant/Cormorant-Italic%5Bwght%5D.ttf" "$ANDAR/cormorant-i.ttf"
# type and depth for reels/maachis_film.py: chiselled caps for what the storyteller says, a warm italic for the small words, and a model that sees depth so one flame can really light a film frame
MAACHIS="$HOME/.local/share/fonts/maachis"; mkdir -p "$MAACHIS" "$MODELS/depth"
get "$G/rakkas/Rakkas-Regular.ttf" "$MAACHIS/rakkas.ttf"; get "$G/tirodevanagarihindi/TiroDevanagariHindi-Regular.ttf" "$MAACHIS/tiro.ttf"; get "$G/tirodevanagarihindi/TiroDevanagariHindi-Italic.ttf" "$MAACHIS/tiro-i.ttf"
get "https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/main/onnx/model.onnx" "$MODELS/depth/da2s.onnx"
get "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesr-general-x4v3.pth" "$HOME/.cache/forma-studio/realesr-general-x4v3.pth"                # sharpens photos (photoprep) and small people in film shots (filmsharp)
