git clone https://github.com/livekit/ros-portal.git
cd ros-portal
mkdir -p src/externals/
vcs import --recursive --skip-existing src/externals < external.repos
colcon build --packages-up-to ros_portal

