#!/usr/bin/env bash
# Rebuilds every 3D asset from source. Needs Blender 5.x and Node.
#   tools/build-assets.sh            model, light bake, compression, interior
#   tools/build-assets.sh model      model only, into tools/blender/out (seconds)
#   tools/build-assets.sh light      light bake only, into tools/blender/out (needs a model build first)
#   tools/build-assets.sh publish    copy the ship, its light map and its layout into the site, if they match
#   tools/build-assets.sh interior   interior only
#   tools/build-assets.sh room       the walkable rooms: model, light bake, compression
#   tools/build-assets.sh room ID    one of them: bridge, wireless or staircase
#   tools/build-assets.sh wreck [ID] the same rooms as they lie in the wreck (needs the room itself built first)
set -euo pipefail
cd "$(dirname "$0")/.."
BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
OUT="tools/blender/out"
WHAT="${1:-all}"
run() { "$BLENDER" --background --factory-startup --python-exit-code 1 --python "$@"; }
mkdir -p "$OUT" public/assets

if [[ "$WHAT" == all || "$WHAT" == model ]]; then
  run tools/blender/build_ship.py -- --out "$OUT" | grep -E '^\[|Error|error' || true
  # 16-bit positions and light-map coordinates; `optimize` is avoided because it prunes the texture coordinates
  npx --no-install gltf-transform meshopt "$OUT/ship.raw.glb" "$OUT/ship.glb" --level medium \
    --quantize-position 16 --quantize-texcoord 16 --quantize-normal 10 --quantize-color 8
  run tools/blender/check_ship.py -- "$OUT/ship.raw.glb" "$OUT/ship.glb" | grep -E '^\[|Error|error|FAIL'
fi

if [[ "$WHAT" == all || "$WHAT" == light ]]; then
  run tools/blender/bake_light.py -- --blend "$OUT/ship.blend" --out "$OUT" --webp "$OUT/ship-light.webp" | grep -E '^\[|Error|error'
fi

# Rebuilding moves the light-map coordinates, so the model and the map only ever go out together.
if [[ "$WHAT" == all || "$WHAT" == publish ]]; then
  if ! cmp -s "$OUT/ship.atlas" "$OUT/light.atlas"; then
    echo "FAIL the light map was baked for a different build of the ship; run: tools/build-assets.sh light" >&2
    exit 1
  fi
  cp "$OUT/ship.glb" "$OUT/ship-light.webp" public/assets/
  cp "$OUT/ship-layout.json" src/data/ship-layout.json
fi

# The interior has its own script; it writes public/assets/interior.glb itself.
if [[ "$WHAT" == all || "$WHAT" == interior ]]; then
  if [[ -f tools/blender/build_interior.py ]]; then
    run tools/blender/build_interior.py | grep -E '^\[|Error|error' || true
  fi
fi

# The walkable rooms. Each script models, bakes and publishes its own (docs/ROOMS-CONTRACT.md).
if [[ "$WHAT" == all || "$WHAT" == room ]]; then
  for id in ${2:-bridge wireless staircase}; do
    run "tools/blender/rooms/$id.py" | grep -E '^\[room\]|Error|error'
  done
  npx --no-install vitest run tests/unit/rooms.test.ts
fi

# The rooms in the wreck. Their outline is drawn after the rooms of 1912, so those come first.
if [[ "$WHAT" == all || "$WHAT" == wreck ]]; then
  for id in ${2:-bridge wireless staircase}; do
    run tools/blender/rooms/wreck.py -- "$id" | grep -E '^\[wreck\]|Error|error'
  done
  npx --no-install vitest run tests/unit/wreck.test.ts
fi
ls -l public/assets public/assets/rooms
