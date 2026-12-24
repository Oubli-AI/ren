docker pull livekit/ros-portal:<ros_distro>

docker run --rm \
  --network host \
  --env LIVEKIT_URL=<url> \
  --env LIVEKIT_TOKEN=<token> \
  --volume /tmp/all_topics.yaml:/config/ros_portal.yaml:ro \
  livekit/ros-portal:<ros_distro> \
  ros2 launch ros_portal ros_portal.launch.py \
  config_path:=/config/ros_portal.yaml

