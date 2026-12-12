#!/usr/bin/env python3

from __future__ import annotations

import sys
import threading
from typing import Set

from pynput import keyboard
import rospy
from std_msgs.msg import String


class ControlNode:
    def __init__(self) -> None:
        rospy.init_node("control_node", anonymous=False)
        self.control_pub = rospy.Publisher("/keyboard_control", String, queue_size=20)
        self._lock = threading.Lock()
        self._pressed: Set[str] = set()
        self._pending_taps: Set[str] = set()
        self._listener = keyboard.Listener(
            on_press=self._on_press,
            on_release=self._on_release,
        )
        rospy.loginfo(
            "control_node initialized. Publishing keyboard commands to /keyboard_control."
        )

    def _key_to_command(self, key) -> str:
        """Map pynput key objects to uppercase command strings."""
        if key == keyboard.Key.left:
            return "LEFT"
        if key == keyboard.Key.right:
            return "RIGHT"
        if key == keyboard.Key.space:
            return "SHOOT"
        return ""

    def _on_press(self, key) -> None:
        cmd = self._key_to_command(key)
        if not cmd:
            return
        with self._lock:
            if cmd not in self._pressed:
                self._pressed.add(cmd)
                self._pending_taps.add(cmd)

    def _on_release(self, key) -> None:
        cmd = self._key_to_command(key)
        if not cmd:
            return
        with self._lock:
            self._pressed.discard(cmd)

    def run(self) -> None:
        print("\n=== Keyboard Control (control_node) ===")
        print("  Left / Right Arrows : Move ship (LEFT / RIGHT)")
        print("  SPACE               : Shoot / Start game (SHOOT)")
        print("  Ctrl+C in terminal  : Exit control_node\n")

        self._listener.start()
        rate = rospy.Rate(20)
        try:
            while not rospy.is_shutdown() and self._listener.running:
                with self._lock:
                    to_send = list(self._pressed | self._pending_taps)
                    self._pending_taps.clear()
                for cmd in to_send:
                    self.control_pub.publish(String(data=cmd))
                    rospy.loginfo("Published command: %s", cmd)
                rate.sleep()
        except KeyboardInterrupt:
            rospy.loginfo("Shutting down control_node.")
        finally:
            self._listener.stop()


def main() -> None:
    try:
        node = ControlNode()
        node.run()
    except rospy.ROSInterruptException:
        pass
    except Exception as exc:
        print(f"control_node error: {exc}", file=sys.stderr)


if __name__ == "__main__":
    main()