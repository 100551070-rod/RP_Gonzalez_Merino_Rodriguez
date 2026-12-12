from setuptools import find_packages, setup

package_name = 'robot_info2'

setup(
    name=package_name,
    version='0.2.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Student',
    maintainer_email='student@example.com',
    description='ROS2 listener node for bridged /keyboard_control commands.',
    license='MIT',
    entry_points={
        'console_scripts': [
            'robot_info2_node = robot_info2.robot_info2_node:main',
            'info_ros2_node = robot_info2.robot_info2_node:main',
        ],
    },
)
