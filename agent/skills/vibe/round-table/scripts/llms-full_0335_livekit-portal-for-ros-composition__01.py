from launch_ros.actions import ComposableNodeContainer
from launch_ros.descriptions import ComposableNode

container = ComposableNodeContainer(
    name='robot_container',
    namespace='',
    package='rclcpp_components',
    executable='component_container',
    composable_node_descriptions=[
        ComposableNode(
            package='ros_portal',
            plugin='ros_portal::RosPortal',
            name='ros_portal',
            parameters=[{'config_path': '/path/to/config.yaml'}],
        ),
        # Add other composable nodes here
    ],
)

