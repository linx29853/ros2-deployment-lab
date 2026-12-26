#!/bin/bash
set -e
cd "$(dirname "$0")/.."
source install/setup.bash
export FASTRTPS_DEFAULT_PROFILES_FILE="$PWD/bench/shm.xml"
export ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-92}
export ROS_LOG_DIR=$(mktemp -d)
echo "$ROS_LOG_DIR"
bin=install/robot_deployment/lib/robot_deployment
"$bin/observation" >"$ROS_LOG_DIR/obs" 2>&1 &
obs=$!
"$bin/inference" --ros-args -p chunk_size:=30 -p delay_ms:="${1:-200.0}" >"$ROS_LOG_DIR/inf" 2>&1 &
inf=$!
trap 'kill -INT "$obs" "$inf" 2>/dev/null || true' EXIT
timeout -s INT 9 "$bin/execution" --ros-args -p low_watermark:="${2:-15}" >"$ROS_LOG_DIR/exec" 2>&1 || test $? = 124
grep 'executed=' "$ROS_LOG_DIR/exec"
