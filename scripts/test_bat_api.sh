#!/usr/bin/env bash
# Quick test script for BattyBirdNET-Pi API and Dusk-to-Dawn queries
set -euo pipefail

BATTY_HOST="${1:-battybird.local}"
echo "=========================================================="
echo "Testing BattyBirdNET-Pi API at http://${BATTY_HOST}/"
echo "=========================================================="

echo -e "\n1. Querying Dusk-to-Dawn bat detections:"
curl -s "http://${BATTY_HOST}/avian/api/birdnet-api.php?action=recent&hours=dusk-to-dawn" | python3 -m json.tool || true

echo -e "\n2. Querying Today bat detections:"
curl -s "http://${BATTY_HOST}/avian/api/birdnet-api.php?action=recent&hours=today" | python3 -m json.tool || true

echo -e "\n3. Testing System Health / Status API:"
curl -s "http://${BATTY_HOST}/avian/api/birdnet-status.php" | python3 -m json.tool || true

echo -e "\nAPI verification completed."
