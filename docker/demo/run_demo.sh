#!/usr/bin/env bash
# Run monocular SLAM on one TUM sequence and compare it with the paper.
# Environment:
#   SEQ      fr1_desk (default), fr3_teddy or fr3_office
#   DATA     folder of the sequences (default /data)
#   MASKS    folder with <SEQ>/000000.txt ... (default: bundled archive)
#   OBJECTS  1 (default) or 0: empty detections, i.e. plain ORB-SLAM2
#   MODE     mono (default) or rgbd
#   RATE     playback rate (default 0.5; 1.0 = recorded speed)
#   STRICT   1: exit code 0 only if every criterion is met (default 0, see evaluate.py)
#   OUT      folder for the results (default: a temporary folder)
set -euo pipefail

SEQ=${SEQ:-fr1_desk}
DATA=${DATA:-/data}
MODE=${MODE:-mono}
RATE=${RATE:-0.5}
OBJECTS=${OBJECTS:-1}
ROOT=/opt/convexhull
WORK=$(mktemp -d)
OUT=${OUT:-$WORK/out}
mkdir -p "$OUT"

case "$SEQ" in
  fr1_desk)   DIR=rgbd_dataset_freiburg1_desk; URL=freiburg1; YAML=TUM1.yaml ;;
  fr3_teddy)  DIR=rgbd_dataset_freiburg3_teddy; URL=freiburg3; YAML=TUM3.yaml ;;
  fr3_office) DIR=rgbd_dataset_freiburg3_long_office_household; URL=freiburg3; YAML=TUM3.yaml ;;
  *) echo "unknown SEQ $SEQ"; exit 2 ;;
esac
if [ ! -f "$DATA/$DIR/groundtruth.txt" ]; then
  echo "[demo] downloading $DIR"
  if [ ! -f "$DATA/$DIR.tgz" ]; then
    curl -fsSL --retry 5 -C - -o "$DATA/$DIR.tgz.part" \
      "https://cvg.cit.tum.de/rgbd/dataset/$URL/$DIR.tgz"
    mv "$DATA/$DIR.tgz.part" "$DATA/$DIR.tgz"
  fi
  tar -xzf "$DATA/$DIR.tgz" -C "$DATA"
fi

# The code reads <sequence>/segmentation_txt/%06d.txt: build a sequence folder with links.
RUN=$WORK/sequence
mkdir -p "$RUN/segmentation_txt"
for item in rgb depth rgb.txt depth.txt groundtruth.txt; do
  ln -s "$DATA/$DIR/$item" "$RUN/$item"
done
FRAMES=$(grep -vc '^#' "$RUN/rgb.txt")
if [ "$OBJECTS" = 1 ]; then
  if [ -n "${MASKS:-}" ]; then
    cp "$MASKS/$SEQ"/*.txt "$RUN/segmentation_txt/"
  elif [ ! -f "$ROOT/docker/demo/masks_$SEQ.tar.gz" ]; then
    echo "no masks for $SEQ in the image: make them with docker/Dockerfile.masks and set MASKS"
    exit 2
  else
    tar -xzf "$ROOT/docker/demo/masks_$SEQ.tar.gz" -C "$RUN/segmentation_txt"
  fi
else
  for ((i = 0; i < FRAMES; i++)); do : > "$(printf '%s/%06d.txt' "$RUN/segmentation_txt" "$i")"; done
fi
echo "[demo] $SEQ $MODE objects=$OBJECTS rate=$RATE frames=$FRAMES mask_files=$(find "$RUN/segmentation_txt" -name '*.txt' | wc -l)"

LIST=$RUN/rgb.txt
if [ "$MODE" = rgbd ]; then
  LIST=$WORK/associations.txt
  # The code numbers the segmentation files by processed image; images without a depth image
  # are left out here, so the files are renumbered.
  python3 "$ROOT/docker/demo/associate.py" "$RUN/rgb.txt" "$RUN/depth.txt" "$RUN/segmentation_txt" > "$LIST"
fi

# The program reads ./parameters and ./masks/mask.png (not used by the method, but
# written back for every frame: here one white pixel) and writes its results to the current folder.
mkdir -p "$WORK/run/masks"
cd "$WORK/run"
echo iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAAAAAA6fptVAAAACklEQVR4nGP4DwABAQEAsTj2FAAAAABJRU5ErkJggg== | base64 -d > masks/mask.png
ln -s "$ROOT/parameters" parameters
sed -e '$a DepthMapFactor: 5000.0' -e '$a ThDepth: 40.0' -e '$a Camera.bf: 40.0' "$ROOT/settings/$YAML" > settings.yaml
status=0
timeout 3000 "$ROOT/build/run_tum" "$MODE" "$ROOT/Vocabulary/ORBvoc.bin" settings.yaml "$RUN" "$LIST" "$RATE" \
  > "$OUT/slam.log" 2>&1 || status=$?
grep -E '^\[run_tum\]|map object|ini object|bad object num' "$OUT/slam.log" || true
cp KeyFrameTrajectory.txt Object*.txt "$OUT/" 2>/dev/null || true
if [ "$status" != 0 ]; then
  tail -n 15 "$OUT/slam.log"
  echo "[demo] run_tum ended with status $status"
  echo "[demo] the SLAM program did not finish"
  exit 1
fi
FLAGS=()
if [ "$MODE" = rgbd ]; then FLAGS+=(--rgbd); fi
if [ "$OBJECTS" != 1 ]; then FLAGS+=(--baseline); fi
python3 "$ROOT/docker/demo/evaluate.py" "$SEQ" "$RUN" "$OUT" ${FLAGS[@]+"${FLAGS[@]}"}
