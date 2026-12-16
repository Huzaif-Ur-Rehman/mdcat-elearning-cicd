#!/usr/bin/env bash
# Blue-Green deploy to staging with health gate + automatic rollback (Docker version).
# Usage: ci/deploy.sh <image-tag>
set -euo pipefail
TAG="$1"; STATE=ci/active_color; ACTIVE=$(cat $STATE 2>/dev/null || echo blue)
NEW=$([ "$ACTIVE" = blue ] && echo green || echo blue)
PORT=$([ "$NEW" = blue ] && echo 5001 || echo 5002)

docker rm -f "app-$NEW" 2>/dev/null || true
docker run -d --name "app-$NEW" -p "$PORT:5000" "mdcat-elearning:$TAG"

echo "Health-checking $NEW on :$PORT ..."
for i in $(seq 1 12); do
  if curl -fs "http://localhost:$PORT/health" >/dev/null; then OK=1; break; fi
  sleep 3
done
if [ -z "${OK:-}" ]; then
  echo "HEALTH CHECK FAILED -> keeping $ACTIVE live, removing $NEW"
  docker rm -f "app-$NEW"; exit 1
fi

echo "$NEW" > $STATE                                  # switch router (nginx upstream) to NEW
echo "Switched traffic $ACTIVE -> $NEW; soak monitoring 60 s"
BAD=0
for i in $(seq 1 20); do
  if curl -fs "http://localhost:$PORT/health" >/dev/null; then BAD=0; else BAD=$((BAD+1)); fi
  if [ "$BAD" -ge 3 ]; then
    echo "$ACTIVE" > $STATE; docker rm -f "app-$NEW"
    echo "AUTOMATIC ROLLBACK to $ACTIVE"; exit 1
  fi
  sleep 3
done
docker rm -f "app-$ACTIVE" 2>/dev/null || true
echo "Deployment of $TAG succeeded; $NEW is stable"
