#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
UNITY="${UNITY:-/Applications/Unity/Hub/Editor/6000.3.29f1/Unity.app/Contents/MacOS/Unity}"
APP="$ROOT/Builds/OneBillionTokens.app/Contents/MacOS/One Billion Tokens"

cmd="${1:-help}"
case "$cmd" in
  art)
    echo "==> Rebuilding Blender 3D models, textures, button glyphs & audio..."
    for f in token cabinet cabinet_heroes machines lobby_props tools relics; do
      blender -b --factory-startup -P "$ROOT/art/blender/${f}.py"
    done
    uv run --with numpy --with scipy --with pillow python "$ROOT/art/pile/deposit.py" --domain 64
    uv run --with pillow --with numpy python "$ROOT/art/textures/surfaces.py"
    uv run --with pillow --with resvg-py python "$ROOT/art/ui/buttons.py"
    if [ -n "${ELEVENLABS_API_KEY:-}${ELEVENLABS_API_KEY_FILE:-}" ]; then
      uv run --with numpy --with scipy --with soundfile --with pyloudnorm --with librosa python "$ROOT/art/audio/eleven.py" sfx music vo
    else
      echo "    (skipping audio: set ELEVENLABS_API_KEY to regenerate it with ElevenLabs)"
    fi
    ;;
  scene)
    "$UNITY" -batchmode -quit -projectPath "$ROOT/game" -executeMethod OBT.EditorTools.SceneBuilder.BuildGame
    ;;
  mac)
    "$UNITY" -batchmode -quit -projectPath "$ROOT/game" -executeMethod OBT.EditorTools.Builder.CliMac
    ;;
  windows)
    "$UNITY" -batchmode -quit -projectPath "$ROOT/game" -executeMethod OBT.EditorTools.Builder.Windows
    ;;
  linux)
    "$UNITY" -batchmode -quit -projectPath "$ROOT/game" -executeMethod OBT.EditorTools.Builder.Linux
    ;;
  web)
    "$UNITY" -batchmode -quit -projectPath "$ROOT/game" -executeMethod OBT.EditorTools.Builder.Web
    rm -rf "$ROOT/site/play" && mkdir -p "$ROOT/site/play"
    cp -R "$ROOT/Builds/Web/"* "$ROOT/site/play/"
    echo "WebGL copied to site/play/ for GitHub Pages!"
    ;;
  ios)
    "$UNITY" -batchmode -quit -buildTarget iOS -projectPath "$ROOT/game" -executeMethod OBT.EditorTools.Builder.Ios
    ;;
  bot)
    OUT="${2:-/tmp/obt_bot.log}"
    "$APP" -batchmode -obt-bot "$OUT"
    cat "$OUT"
    ;;
  smoke)
    OUT="${2:-/tmp/obt_smoke}"
    "$APP" -batchmode -obt-smoke "$OUT"
    cat "$OUT/smoke.txt"
    ;;
  smoke-phone)
    OUT="${2:-/tmp/obt_smoke_phone}"
    "$APP" -batchmode -obt-smoke "$OUT" -obt-phone
    cat "$OUT/smoke.txt"
    ;;
  *)
    echo "Usage: bash scripts/build_all.sh {art|scene|mac|windows|linux|web|ios|bot|smoke|smoke-phone}"
    ;;
esac
