#!/bin/bash
# Синхронізує coursework/models/ з models/ проєкту коду mapz-lab11 (одне джерело остаточних моделей).
# ./sync_models.sh <шлях до клону mapz-lab11>
set -e
SRC="$(cd "$(dirname "$0")/../models" && pwd)"
DST="${1:?вкажіть шлях до клону mapz-lab11}/models"
rm -rf "$DST" && mkdir -p "$DST" && cp "$SRC"/* "$DST"/
diff -r "$SRC" "$DST" && echo "models/ збігається з coursework/models/"
