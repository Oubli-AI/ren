ros2 service call /ros_portal/ros2_service_call \
  ros_portal_msgs/srv/Ros2ServiceCall \
  "{participant_id: 'robot-01',
    service: '/set_bool',
    msg_type: 'std_srvs/srv/SetBool',
    payload: '{data: true}'}"

