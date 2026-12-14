#!/usr/bin/env bash
set -euo pipefail

FLUTTER_DIR="/tmp/flutter"
if [ ! -d "$FLUTTER_DIR" ]; then
  git clone --depth 1 -b stable https://github.com/flutter/flutter.git "$FLUTTER_DIR"
fi
export PATH="$FLUTTER_DIR/bin:$PATH"

flutter config --enable-web --no-analytics
flutter pub get
API_URL="${OJT_API_URL:-https://ojt-monitor-api.vercel.app}"
flutter build web --release --dart-define="OJT_API_URL=${API_URL}"
