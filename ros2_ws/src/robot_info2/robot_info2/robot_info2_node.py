#!/usr/bin/env python3
"""ROS2 listener node that receives /keyboard_control commands bridged from ROS1."""

from __future__ import annotations

import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class RobotInfo2Node(Node):
    """Subscribes to /keyboard_control (std_msgs/String) via ros1_bridge."""

    def __init__(self) -> None:
        super().__init__("info_ros2_node")
        self._command_count: int = 0
        self._subscription = self.create_subscription(
            String,
            "/keyboard_control",
            self._keyboard_callback,
            10,
        )
        self.get_logger().info(
            "info_ros2_node (robot_info2_node.py) started. Listening on /keyboard_control..."
        )

    def _keyboard_callback(self, msg: String) -> None:
        self._command_count += 1
        self.get_logger().info(
            f"[ROS2 #{self._command_count}] Received /keyboard_control command: '{msg.data}'"
        )


def main(args=None) -> None:
    rclpy.init(args=args)
    node = RobotInfo2Node()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info("Shutting down info_ros2_node.")
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
