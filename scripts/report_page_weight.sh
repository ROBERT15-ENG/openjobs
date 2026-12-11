#!/usr/bin/env bash
# Report Next.js route JS weight after build (employer triage pages).
set -euo pipefail
cd "$(dirname "$0")/../web"
npm run build 2>&1 | tee /tmp/openjobs-build.log
grep -E 'employer/applications|employer/pipeline' /tmp/openjobs-build.log || true
echo "---"
echo "Shared First Load JS (see build output above); employer/applications and pipeline use dynamic import for heavy client chunks."