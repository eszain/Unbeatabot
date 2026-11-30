"""Start the game manager with the fake arm (default) or the real one.

    ros2 launch unbeatabot unbeatabot.launch.py                          # fake arm, you are X
    ros2 launch unbeatabot unbeatabot.launch.py fake:=false player:=O    # real arm, you are O
    ros2 launch unbeatabot unbeatabot.launch.py input:=markers           # the camera reads the markers
    ros2 launch unbeatabot unbeatabot.launch.py input:=camera camera:=1  # no markers: judged by shape
    ros2 launch unbeatabot unbeatabot.launch.py view:=true               # also open the game screen
    ros2 launch unbeatabot unbeatabot.launch.py first:=robot             # the robot always starts

Before each game the game screen asks who goes first (first:=ask, the default). Without the
screen, answer with: ros2 topic pub --once /first_player std_msgs/msg/String "{data: player}"
or set first:=player or first:=robot.

With input:=keyboard (the default), enter your moves from a second terminal, because the
keyboard node reads stdin:

    ros2 run unbeatabot keyboard_input

With input:=markers or input:=camera, start with the board empty and in the camera's view.
Whenever something publishes /board_state, the game manager also takes your moves from it.
"""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess
from launch.conditions import IfCondition, UnlessCondition
from launch.substitutions import LaunchConfiguration, PythonExpression
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import ExecutableInPackage


def generate_launch_description():
    fake = LaunchConfiguration('fake')
    player = ParameterValue(LaunchConfiguration('player'), value_type=str)
    camera = ParameterValue(LaunchConfiguration('camera'), value_type=str)
    first = ParameterValue(LaunchConfiguration('first'), value_type=str)
    use_camera = PythonExpression(["'", LaunchConfiguration('input'), "' == 'camera'"])
    use_markers = PythonExpression(["'", LaunchConfiguration('input'), "' == 'markers'"])
    return LaunchDescription([
        DeclareLaunchArgument('fake', default_value='true',
                              description='true runs fake_arm, false connects to the real arm'),
        DeclareLaunchArgument('player', default_value='X', choices=['X', 'O'],
                              description="the person's shape; X moves first"),
        DeclareLaunchArgument('first', default_value='ask', choices=['ask', 'player', 'robot'],
                              description='who moves first: ask before every game, or always player or robot'),
        DeclareLaunchArgument('ip', default_value='192.168.1.10',
                              description='address of the real arm (fake:=false)'),
        DeclareLaunchArgument('input', default_value='keyboard', choices=['keyboard', 'camera', 'markers'],
                              description='markers starts marker_input, camera starts camera_input; '
                                          'keyboard_input is run by hand'),
        DeclareLaunchArgument('camera', default_value='0',
                              description='camera device number or stream URL (input:=markers or camera)'),
        DeclareLaunchArgument('view', default_value='false', choices=['true', 'false'],
                              description='true starts the game screen, game_view'),
        Node(package='unbeatabot', executable='fake_arm', output='screen',
             condition=IfCondition(fake)),
        # Not a launch_ros Node: that adds --ros-args, which the driver's argument parser rejects.
        ExecuteProcess(
            cmd=[ExecutableInPackage(package='kinova_gen3', executable='kinova_gen3_node'),
                 '--ip', LaunchConfiguration('ip')],
            output='screen', condition=UnlessCondition(fake)),
        Node(package='unbeatabot', executable='game_manager', output='screen',
             parameters=[{'player': player, 'first': first}]),
        Node(package='unbeatabot', executable='camera_input', output='screen',
             parameters=[{'player': player, 'camera': camera}], condition=IfCondition(use_camera)),
        Node(package='unbeatabot', executable='marker_input', output='screen',
             parameters=[{'camera': camera}], condition=IfCondition(use_markers)),
        Node(package='unbeatabot', executable='game_view', output='screen',
             condition=IfCondition(LaunchConfiguration('view'))),
    ])
