#!/bin/bash
# Sets this project up on a new computer, then proves that it works. Mac or Linux. Safe to run again: finished steps are skipped.
#   ./setup.sh          everything
#   ./setup.sh check    only the tests
#   ./setup.sh tune     only measure the fastest settings for this computer
# An agent should read SETUP.md first. Written for bash 3.2, the one on every Mac.
cd "$(dirname "$0")" || exit 1
ROOT="$PWD"; LOG="$ROOT/setup/log"; mkdir -p "$LOG"; WHAT="${1:-all}"; BAD=0; WARN=0; SUMMARY="$LOG/summary.txt"; : > "$SUMMARY"
say() { echo "$*" | tee -a "$SUMMARY"; }
stop() { say "STOPPED: $*"; exit 3; }   # 3 means: the person has to do something
# step <name> <command...>: runs it, keeps its output in setup/log, and says how it went
step() { local n="$1" f z; shift; f="$LOG/$(echo "$n" | tr ' /' '--').txt"; z=$SECONDS; if "$@" > "$f" 2>&1; then say "ok    $n ($((SECONDS - z)) s)"; return 0; fi; say "${WORD:-FAIL}  $n. Read $f"; tail -n 4 "$f" | cut -c1-300 | sed 's/^/        /'; return 1; }
need() { step "$@" || { BAD=$((BAD + 1)); return 1; }; }
maybe() { WORD=warn step "$@" || WARN=$((WARN + 1)); return 0; }
have() { command -v "$1" > /dev/null 2>&1; }

programs() {
  if [ "$(uname)" = Darwin ]; then
    local v; v="$(sw_vers -productVersion)"; [ "${v%%.*}" -ge 15 ] || stop "Remotion needs macOS 15 or newer and this is $v. Update macOS in System Settings > General > Software Update."
    for b in /opt/homebrew/bin/brew /usr/local/bin/brew; do [ -x "$b" ] && eval "$("$b" shellenv)" && break; done
    have brew || stop 'Homebrew is missing. The person must install it, because it asks for their Mac password. In Terminal: /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"'
    local list=""; have ffmpeg || list="$list ffmpeg"; have python3.13 || list="$list python@3.13"; have gh || list="$list gh"
    if ! have node || [ "$(node -p 'process.versions.node.split(".")[0]')" -lt 20 ]; then list="$list node"; fi
    if [ -n "$list" ]; then need "programs:$list" brew install $list || return 1; fi
  fi
  for p in ffmpeg ffprobe node npm git; do have $p || stop "$p is missing. Install it with this system's package manager, then run ./setup.sh again."; done
  [ "$(node -p 'process.versions.node.split(".")[0]')" -ge 20 ] || stop "node is $(node -v), and 20 or newer is needed."
  PY=""; for p in python3.13 python3.14 python3.12 python3.11; do have $p && PY="$(command -v $p)" && break; done
  [ -n "$PY" ] || stop "Python 3.11 or newer is missing."
  ffmpeg -hide_banner -encoders 2>/dev/null | grep -q libx264 || stop "this ffmpeg has no libx264. Install a complete one."
  local gb; gb=$(df -Pk "$ROOT" | awk 'NR==2 {print int($4 / 1048576)}'); [ "$gb" -ge 12 ] || [ -d studio/node_modules ] || stop "only $gb GB is free on this disk. Setup and the first video need about 12 GB."
  say "ok    programs: $("$PY" -V), node $(node -v), $(ffmpeg -version | head -1 | cut -d' ' -f1-3)"
}
# The exact versions the approved video was made with. yt-dlp is always the newest, because YouTube keeps changing.
python_tools() { [ -x .venv/bin/python ] || "$PY" -m venv .venv || return 1
  .venv/bin/python -m pip install -q --upgrade pip && .venv/bin/python -m pip install -q -c setup/tools.txt -e "./tools/clipfinder[mcp]" -e "./tools/picfinder[mcp]" -e "./tools/mapmaker[mcp]" && .venv/bin/python -m pip install -q --upgrade --upgrade-strategy only-if-needed "yt-dlp[default]"; }
speech_tools() { [ -x studio/.speech/bin/python ] || "$PY" -m venv studio/.speech || return 1
  studio/.speech/bin/python -m pip install -q --upgrade pip && studio/.speech/bin/python -m pip install -q -r setup/speech.txt; }
studio_packages() { cmp -s studio/package-lock.json studio/node_modules/.setup-lock && return 0; npm --prefix studio ci --no-fund --no-audit && cp studio/package-lock.json studio/node_modules/.setup-lock; }
speech_models() { studio/.speech/bin/python -c "from faster_whisper import WhisperModel as W; [W(m, device='cpu', compute_type='int8', download_root='studio/models/hf/hub') for m in ('small.en', 'base.en')]"; }

install() {
  programs || return 1
  need "python tools" python_tools || return 1
  need "studio packages" studio_packages || return 1
  need "speech tools" speech_tools
  need "downloads: borders, stand-in voice, cutout model" .venv/bin/python setup/fetch.py
  need "downloads: speech models" speech_models
  maybe "clips and pictures from their sources" .venv/bin/python setup/media.py
  [ $BAD -eq 0 ]
}
check() { [ -x .venv/bin/python ] || stop "run ./setup.sh first"; .venv/bin/python setup/check.py "$@"; }

case "$WHAT" in
  all) install || { say ""; say "Setup is not finished. Fix the first FAIL above and run ./setup.sh again."; exit 1; }
       maybe "tune to this computer" node studio/studio.mjs tune stage-demo; check | tee -a "$SUMMARY"; [ "${PIPESTATUS[0]}" -eq 0 ] || BAD=$((BAD + 1)) ;;
  check) shift; check "$@" | tee -a "$SUMMARY"; [ "${PIPESTATUS[0]}" -eq 0 ] || BAD=$((BAD + 1)) ;;
  tune) node studio/studio.mjs tune stage-demo; exit $? ;;
  *) echo "Use: ./setup.sh [all|check|tune]"; exit 2 ;;
esac
say ""; if [ $BAD -eq 0 ]; then say "READY. ${WARN} optional step(s) failed."; else say "NOT READY: $BAD step(s) failed. Details are in setup/log/."; exit 1; fi
