#!/bin/bash
# One Unbeatabot process in its own terminal (WSL). tools/game_terminals.ps1 opens one tab per process.
#
#     bash tools/game_terminal.sh driver|markers|bridge|game
#
# Uses the WSL workspace at ~/unbeatabot/ros2_ws (README "Setup", HANDOFF.md). The tab stays open
# after the process stops, so its last lines can be read.
source /opt/ros/jazzy/setup.bash
source ~/unbeatabot/ros2_ws/install/setup.bash
export ROS_DOMAIN_ID=87 ROS_LOCALHOST_ONLY=1
cd "$(dirname "$0")/.." || exit 1

case "$1" in
  driver)
    ros2 run kinova_gen3 kinova_gen3_node --ip 192.168.1.10 ;;
  markers)
    # the LifeCam is on Windows: tools/camera_stream.py serves it to WSL over HTTP
    host=$(ip route show default | awk '{print $3}')
    ros2 run unbeatabot marker_input --ros-args -p camera:="http://$host:8765/video" ;;
  bridge)
    ros2 run unbeatabot web_bridge ;;
  game)
    echo 'The game manager parks the arm as soon as it starts.'
    read -r -p 'Hand on the e-stop and the area clear? Press Enter to start it. ' _
    ros2 run unbeatabot game_manager ;;
  *)
    echo "usage: $0 driver|markers|bridge|game" ;;
esac
echo "[$1 stopped]"
exec bash
