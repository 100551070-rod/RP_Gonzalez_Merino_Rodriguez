#!/usr/bin/env python3

from __future__ import annotations

import sys

import rospy
from game_msgs.msg import GameUserMsg


class InfoUserNode:
    def __init__(self) -> None:
        rospy.init_node("info_user_node", anonymous=False)
        self.user_pub = rospy.Publisher(
            "/user_information", GameUserMsg, queue_size=10, latch=True
        )
        self.name: str = ""
        self.username: str = ""
        self.age: int = 0
        rospy.loginfo("info_user_node initialized. Ready to collect player details.")

    def _prompt_full_name(self) -> str:
        while not rospy.is_shutdown():
            value = input("Enter player's full name: ").strip()
            if value:
                return value
            rospy.logwarn("Full name cannot be empty. Please try again.")
        return ""

    def _prompt_username(self) -> str:
        while not rospy.is_shutdown():
            value = input("Enter player's username: ").strip()
            if not value:
                rospy.logwarn("Username cannot be empty. Please try again.")
                continue
            if " " in value:
                rospy.logwarn("Username cannot contain spaces. Please try again.")
                continue
            return value
        return ""

    def _prompt_age(self) -> int:
        while not rospy.is_shutdown():
            raw_value = input("Enter player's age: ").strip()
            try:
                age = int(raw_value)
            except ValueError:
                rospy.logwarn("Invalid age '%s'. Please enter a whole number.", raw_value)
                continue
            if 1 <= age <= 120:
                return age
            rospy.logwarn("Age must be between 1 and 120. Please try again.")
        return 0

    def collect_user_info(self) -> bool:
        print("\n=== Player Registration (info_user_node) ===")
        try:
            self.name = self._prompt_full_name()
            if rospy.is_shutdown() or not self.name:
                return False

            self.username = self._prompt_username()
            if rospy.is_shutdown() or not self.username:
                return False

            self.age = self._prompt_age()
            if rospy.is_shutdown() or self.age <= 0:
                return False
        except (EOFError, KeyboardInterrupt):
            rospy.loginfo("User input interrupted. Shutting down info_user_node.")
            return False

        rospy.loginfo(
            "Validated player info: name='%s', username='%s', age=%d.",
            self.name,
            self.username,
            self.age,
        )
        return True

    def publish_user_info(self) -> None:
        msg = GameUserMsg()
        msg.name = self.name
        msg.username = self.username
        msg.age = self.age

        rospy.sleep(0.5)
        self.user_pub.publish(msg)
        rospy.loginfo(
            "Published GameUserMsg to /user_information (latched) for game_node and result_game_node."
        )

    def run(self) -> None:
        if not self.collect_user_info():
            return
        self.publish_user_info()
        rospy.loginfo("info_user_node keeping latched topic active. Press Ctrl+C to exit.")
        rospy.spin()


def main() -> None:
    try:
        node = InfoUserNode()
        node.run()
    except rospy.ROSInterruptException:
        pass
    except Exception as exc:
        print(f"info_user_node error: {exc}", file=sys.stderr)


if __name__ == "__main__":
    main()
