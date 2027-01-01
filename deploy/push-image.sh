#!/bin/sh
# Build the NCF image and push it to the company registry (Linux / macOS).
#   ./deploy/push-image.sh registry.example.uz:5000
# Two tags are pushed: "latest" and the build time (to return to an older version).
set -e
REGISTRY="${1:?usage: $0 <registry-host:port>}"
TAG="$(date +%Y%m%d-%H%M)"
IMAGE="$REGISTRY/ncf"
cd "$(dirname "$0")/.."

docker login "$REGISTRY"
docker build --platform linux/amd64 --provenance=false -t "$IMAGE:$TAG" -t "$IMAGE:latest" .
docker push "$IMAGE:$TAG"
docker push "$IMAGE:latest"
echo "Done: $IMAGE:latest (the same image: $IMAGE:$TAG)"
