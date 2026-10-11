#!/usr/bin/env bash
# Ждёт, пока балансировщик начнёт отдавать ответы двух разных машин,
# и печатает десять ответов подряд.
set -euo pipefail

PREFIX=${PREFIX:-poeluev-05}
GREETING=${GREETING:-vmlab}
WAIT=${WAIT:-300}

LB_JSON=$(yc load-balancer network-load-balancer get --name "$PREFIX-lb" --format json)
LB_IP=$(jq -r '.listeners[0].address' <<< "$LB_JSON")
LB_PORT=$(jq -r '.listeners[0].port' <<< "$LB_JSON")
if [[ -z "$LB_IP" || "$LB_IP" == "null" || "$LB_PORT" == "null" ]]; then
  echo "у балансировщика $PREFIX-lb нет внешнего адреса или порта" >&2
  exit 1
fi
echo "==> жду ответов двух разных машин от http://$LB_IP:$LB_PORT, не дольше $WAIT с"

declare -A seen=()
while (( SECONDS < WAIT )); do
  answer=$(curl -s --max-time 3 "http://$LB_IP:$LB_PORT" || true)
  case "$answer" in
    "$GREETING on "*) seen["$answer"]=1 ;;
  esac
  if (( ${#seen[@]} >= 2 )); then
    break
  fi
  sleep 2
done

if (( ${#seen[@]} < 2 )); then
  echo "за $WAIT с ответила не больше одной машины" >&2
  exit 1
fi

echo "==> ответили две разные машины, прошло $SECONDS с; десять запросов подряд"
for _ in $(seq 1 10); do
  curl -s --max-time 3 "http://$LB_IP:$LB_PORT" || echo "нет ответа"
done
