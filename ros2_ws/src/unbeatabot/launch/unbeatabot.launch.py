"""Start the game manager with the fake arm (default) or the real one.

    ros2 launch unbeatabot unbeatabot.launch.py                          # fake arm, you are X
    ros2 launch unbeatabot unbeatabot.launch.py fake:=false player:=O    # real arm, you are O

Then enter your moves from a second terminal, because the keyboard node reads stdin:

    ros2 run unbeatabot keyboard_input
"""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess
from launch.conditions import IfCondition, UnlessCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import ExecutableInPackage


def generate_launch_description():
    fake = LaunchConfiguration('fake')
    player = ParameterValue(LaunchConfiguration('player'), value_type=str)
    return LaunchDescription([
        DeclareLaunchArgument('fake', default_value='true',
                              description='true runs fake_arm, false connects to the real arm'),
        DeclareLaunchArgument('player', default_value='X', choices=['X', 'O'],
                              description="the person's shape; X moves first"),
        DeclareLaunchArgument('ip', default_value='192.168.1.10',
                              description='address of the real arm (fake:=false)'),
        Node(package='unbeatabot', executable='fake_arm', output='screen',
             condition=IfCondition(fake)),
        # Not a launch_ros Node: that adds --ros-args, which the driver's argument parser rejects.
        ExecuteProcess(
            cmd=[ExecutableInPackage(package='kinova_gen3', executable='kinova_gen3_node'),
                 '--ip', LaunchConfiguration('ip')],
            output='screen', condition=UnlessCondition(fake)),
        Node(package='unbeatabot', executable='game_manager', output='screen',
             parameters=[{'player': player}]),
    ])
