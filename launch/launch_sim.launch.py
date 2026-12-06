import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, DeclareLaunchArgument, RegisterEventHandler
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():

    package_name = 'my_bot'

    # DEFAULT WORLD FILE PATH
    default_world = os.path.join(
        get_package_share_directory(package_name),
        'worlds',
        'obstacles.world.sdf'
    )

    world = LaunchConfiguration('world')

    # DECLARE WORLD LAUNCH ARGUMENT
    world_arg = DeclareLaunchArgument(
        'world',
        default_value=default_world,
        description='World to load'
    )

    # LAUNCH ROBOT STATE PUBLISHER WITH SIM TIME
    rsp = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([os.path.join(
            get_package_share_directory(package_name), 'launch', 'rsp.launch.py'
        )]),
        launch_arguments={'use_sim_time': 'true'}.items()
    )

    # LAUNCH GAZEBO SIM HARMONIC
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([os.path.join(
            get_package_share_directory('ros_gz_sim'), 'launch', 'gz_sim.launch.py')]),
        launch_arguments={'gz_args': ['-r ', world]}.items()
    )

    # SPAWN ROBOT MODEL INTO GAZEBO
    spawn_entity = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=['-topic', 'robot_description',
                   '-name', 'my_bot',
                   '-z', '0.05'],
        output='screen'
    )

    # SPAWN ROS2_CONTROL CONTROLLERS (JOINT BROADCASTER & DIFF DRIVE)
    joint_broad_spawner = Node(
        package='controller_manager',
        executable='spawner',
        arguments=['joint_broad'],
        output='screen'
    )

    diff_drive_spawner = Node(
        package='controller_manager',
        executable='spawner',
        arguments=['diff_cont'],
        output='screen'
    )

    delayed_joint_broad = RegisterEventHandler(
        event_handler=OnProcessExit(
            target_action=spawn_entity,
            on_exit=[joint_broad_spawner],
        )
    )

    delayed_diff_drive = RegisterEventHandler(
        event_handler=OnProcessExit(
            target_action=joint_broad_spawner,
            on_exit=[diff_drive_spawner],
        )
    )

    # BRIDGE CLOCK, IMU, AND LIDAR TOPICS
    base_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='base_bridge',
        arguments=[
            '/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock',
            '/imu@sensor_msgs/msg/Imu[gz.msgs.IMU',
            '/world/default/model/my_bot/link/laser_frame/sensor/laser/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan',
        ],
        remappings=[
            ('/world/default/model/my_bot/link/laser_frame/sensor/laser/scan', '/scan'),
        ],
        output='screen'
    )

    # BRIDGE NORMAL RGB CAMERA TOPICS
    camera_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='camera_bridge',
        arguments=[
            '/camera/image_raw@sensor_msgs/msg/Image[gz.msgs.Image',
            '/camera/camera_info@sensor_msgs/msg/CameraInfo[gz.msgs.CameraInfo',
        ],
        output='screen'
    )

    # BRIDGE DEPTH CAMERA TOPICS (MATCHING <topic>depth_camera</topic>)
    depth_cam_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='depth_cam_bridge',
        arguments=[
            '/depth_camera/camera_info@sensor_msgs/msg/CameraInfo[gz.msgs.CameraInfo',
            '/depth_camera/image@sensor_msgs/msg/Image[gz.msgs.Image',
            '/depth_camera/depth_image@sensor_msgs/msg/Image[gz.msgs.Image',
        ],
        output='screen'
    )

    # LAUNCH TELEOP KEYBOARD IN A SEPARATE TERMINAL WINDOW
    teleop = Node(
        package='teleop_twist_keyboard',
        executable='teleop_twist_keyboard',
        prefix='gnome-terminal --',
        parameters=[{'stamped': True}],
        remappings=[('/cmd_vel', '/diff_cont/cmd_vel')],
        output='screen'
    )

    return LaunchDescription([
        world_arg,
        rsp,
        gazebo,
        spawn_entity,
        delayed_joint_broad,
        delayed_diff_drive,
        base_bridge,
        camera_bridge,
        depth_cam_bridge,
        teleop,
    ])