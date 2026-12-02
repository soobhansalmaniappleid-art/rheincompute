#!/usr/bin/env bash
# Builds the public marketing site as plain static files (no backend, no portal) for free hosting.
#   bash scripts/build-static-site.sh <empty output directory>
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
output=${1:?Pass an empty output directory}
[[ ! -e $output || -z $(ls -A "$output") ]] || { echo "Output must be empty: $output" >&2; exit 1; }
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

rsync -a --exclude node_modules --exclude .next --exclude out "$root/frontend/" "$work/"
cp -R "$root/frontend/node_modules" "$work/node_modules"
cd "$work"
# Only the marketing pages are published; everything that needs the API stays out.
rm -rf app/dashboard app/admin "app/(auth)" app/api "app/(marketing)/impressum" "app/(marketing)/datenschutz" tests e2e
cat > next.config.ts <<'CONFIG'
import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "export",
  trailingSlash: true,
  images: { unoptimized: true },
};

export default nextConfig;
CONFIG
NEXT_PUBLIC_STATIC_SITE=1 npx next build
mkdir -p "$output"
cp -R out/. "$output/"
printf 'rheincompute.de\n' > "$output/CNAME"
touch "$output/.nojekyll"
echo "Static site ready in $output ($(find "$output" -name '*.html' | wc -l | tr -d ' ') pages)."
