#!/bin/bash
set -e
cd "$(dirname "$0")/.."
export PATH=/usr/bin:/bin
source /opt/ros/humble/setup.bash
source install/local_setup.bash
export ROS_DOMAIN_ID=96 FASTRTPS_DEFAULT_PROFILES_FILE="$PWD/bench/shm.xml"
export ROS_LOG_DIR=$(mktemp -d)
ros2 pkg prefix robot_interfaces
python3 -c 'from robot_deployment import inference, execution; print(inference.__file__, execution.__file__, sep="\n")'
install/robot_deployment/lib/robot_deployment/inference &
server=$!
trap 'kill -INT "$server" 2>/dev/null || true; wait "$server" || true' EXIT
python3 bench/day1.py
