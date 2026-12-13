#!/bin/sh
# Redeploy a TrueNAS SCALE custom app whose image is built on the server.
# Run only after the owner has agreed to the change (the server also runs the HA VM).
#
#   redeploy.sh <ssh-host> <dataset-path> <app> <image:tag> <file> [file...]
#   redeploy.sh nas /mnt/<pool>/faces faces faces:1 service.py Dockerfile
#
# 1. backs up each file already in <dataset-path>/build as <file>.bak-YYYYMMDD
# 2. copies the new files into build/
# 3. builds the image on the server
# 4. redeploys the app (picks up secrets.env changes too; a plain restart doesn't)
# 5. waits for GET /health if HEALTH_URL is set (e.g. HEALTH_URL=http://<service>:8765/health)
#
# Compose changes don't go through here: a custom app keeps its own copy of the compose config. Edit it in the
# app's settings (Apps > app > Edit) and keep the repo copy in step.
set -eu
[ $# -ge 5 ] || { sed -n '2,8p' "$0"; exit 2; }
HOST=$1 DIR=$2 APP=$3 IMAGE=$4
shift 4
DAY=$(date +%Y%m%d)

for f in "$@"; do
  b=$(basename "$f")
  ssh "$HOST" "if [ -f '$DIR/build/$b' ]; then cp -p '$DIR/build/$b' '$DIR/build/$b.bak-$DAY'; fi"
done
scp "$@" "$HOST:$DIR/build/"
ssh "$HOST" "cd '$DIR/build' && sudo docker build -t '$IMAGE' . && sudo midclt call -job app.redeploy '$APP' >/dev/null"
echo "redeployed $APP"

if [ -n "${HEALTH_URL:-}" ]; then
  # The app refuses connections for about 30 s while it comes back.
  for _ in $(seq 1 30); do
    if curl -fsS --max-time 5 "$HEALTH_URL" >/dev/null 2>&1; then
      curl -fsS --max-time 5 "$HEALTH_URL"; echo
      exit 0
    fi
    sleep 5
  done
  echo "health check did not answer within 150 s" >&2
  exit 1
fi
