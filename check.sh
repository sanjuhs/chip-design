#!/usr/bin/env bash
# Run the seven public lab checks without network access.
set -euo pipefail
cd "$(dirname "$0")"
for topic in campaign gate-student streaming-rtl state-memory vocabulary-rom hypernetwork cpu-gpu; do
    printf '\n--- %s ---\n' "$topic"
    (
        cd "lab/$topic"
        if test -f check.py; then
            python3 -B check.py
        else
            python3 -B analyze.py
        fi
    )
done
printf '\nPASS all seven Chip Design labs\n'
