import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    params = os.path.join(
        get_package_share_directory('thruster_pwm_control'),
        'config', 'thruster_pwm_params.yaml')

    return LaunchDescription([
        Node(
            package='thruster_pwm_control',
            executable='pwm_node',
            name='pwm_node',
            parameters=[params],
            output='screen',
        ),
        # keyboard_node 는 대화형 stdin 이 필요하므로 launch 에 넣지 않는다.
        # 별도 터미널: ros2 run thruster_pwm_control keyboard_node
    ])
