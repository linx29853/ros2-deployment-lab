#!/bin/bash
set -e
cd "$(dirname "$0")/.."
source install/bench/setup.bash
export FASTRTPS_DEFAULT_PROFILES_FILE="$PWD/bench/shm.xml"
dir=$(mktemp -d)
echo "$dir"
export ROS_LOG_DIR="$dir"
bin=install/bench/robot_deployment/lib/robot_deployment
run_group(){
 export ROS_DOMAIN_ID=$2
 timeout -k 1 15 "$bin/execution" >"$dir/$1.exec" 2>&1 &
 timeout -k 1 15 "$bin/inference" --ros-args -p depth:=$3 -p delay_ms:=$4 >"$dir/$1.inf" 2>&1 &
 sleep 1
 timeout -k 1 13 "$bin/observation" >"$dir/$1.obs" 2>&1 &
 wait
}
run_group A 84 10 0.0 &
run_group B 85 10 100.0 &
run_group C 86 1 100.0 &
run_group D 87 100 100.0 &
wait
python3 bench/analyze.py "$dir"
