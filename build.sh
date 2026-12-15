#!/bin/sh
# Vercel build: copy the static site into ./dist. $1 is where the repo files are.
set -e
src="${1:-.}"
echo "build dir: $(pwd), source: $src"
rm -rf dist && mkdir -p dist
cp "$src/index.html" dist/app.html
cp "$src/landing.html" dist/index.html
cp -r "$src/vendor" "$src/site" dist/
ls -la dist
