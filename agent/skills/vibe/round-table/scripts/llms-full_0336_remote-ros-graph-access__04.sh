ros2 service call /ros_portal/ros2_topic_pub \
  ros_portal_msgs/srv/Ros2TopicPub \
  "{participant_id: 'robot-01',
    topic: '/cmd_vel',
    msg_type: 'geometry_msgs/msg/Twist',
    payload: '{linear: {x: 0.5}}'}"

