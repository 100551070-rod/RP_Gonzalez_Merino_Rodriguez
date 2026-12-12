#!/usr/bin/env python3
"""ROS1 node responsible solely for capturing Left, Right, and Space keyboard commands."""

from __future__ import annotations

import os
import select
import sys
import termios
import threading
import tty
from typing import Dict, Set

import rospy
from std_msgs.msg import String

try:
    from pynput import keyboard as pynput_keyboard
except ImportError:
    pynput_keyboard = None


class ControlNode:
    """Captures Left, Right, and Space keys and publishes commands to /keyboard_control."""

    ARROW_MAP: Dict[str, str] = {
        "\x1b[C": "RIGHT",
        "\x1b[D": "LEFT",
        "\x1bOC": "RIGHT",
        "\x1bOD": "LEFT",
    }

    def __init__(self) -> None:
        rospy.init_node("control_node", anonymous=False)
        self.control_pub = rospy.Publisher("/keyboard_control", String, queue_size=20)
        self._lock = threading.Lock()
        self._pressed: Set[str] = set()
        self._pending_taps: Set[str] = set()
        rospy.loginfo(
            "control_node initialized. Publishing keyboard commands to /keyboard_control."
        )

    @staticmethod
    def _pynput_key_to_command(key) -> str:
        if pynput_keyboard is None:
            return ""
        if key == pynput_keyboard.Key.left:
            return "LEFT"
        if key == pynput_keyboard.Key.right:
            return "RIGHT"
        if key == pynput_keyboard.Key.space:
            return "SHOOT"
        return ""

    def _on_press(self, key) -> None:
        cmd = self._pynput_key_to_command(key)
        if not cmd:
            return
        with self._lock:
            if cmd not in self._pressed:
                self._pressed.add(cmd)
                self._pending_taps.add(cmd)

    def _on_release(self, key) -> None:
        cmd = self._pynput_key_to_command(key)
        if not cmd:
            return
        with self._lock:
            self._pressed.discard(cmd)

    def _run_pynput(self) -> bool:
        """Run global X11 keyboard listener if pynput is available and display works."""
        if pynput_keyboard is None:
            return False
        try:
            listener = pynput_keyboard.Listener(
                on_press=self._on_press,
                on_release=self._on_release,
            )
            listener.start()
        except Exception as exc:
            rospy.logwarn("pynput unavailable (%s); falling back to terminal input.", exc)
            return False

        print("\n=== Keyboard Control (control_node - global listener) ===")
        print("  Left / Right Arrows : Move ship (LEFT / RIGHT)")
        print("  SPACE               : Shoot / Start game (SHOOT)")
        print("  Ctrl+C in terminal  : Exit control_node\n")

        rate = rospy.Rate(20)
        try:
            while not rospy.is_shutdown() and listener.running:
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
            listener.stop()
        return True

    def _read_terminal_key(self, stdin_fd: int, timeout: float = 0.1) -> str:
        """Read one keypress or ANSI arrow sequence using unbuffered os.read."""
        ready, _, _ = select.select([stdin_fd], [], [], timeout)
        if not ready:
            return ""
        ch = os.read(stdin_fd, 1).decode("utf-8", errors="ignore")
        if ch == "\x1b":
            seq = ch
            for _ in range(2):
                more, _, _ = select.select([stdin_fd], [], [], 0.05)
                if not more:
                    break
                seq += os.read(stdin_fd, 1).decode("utf-8", errors="ignore")
            return seq
        return ch

    def _run_terminal(self) -> None:
        """Fallback unbuffered terminal input reader when pynput is unavailable."""
        stdin_fd = sys.stdin.fileno()
        saved_termios = termios.tcgetattr(stdin_fd)
        print("\n=== Keyboard Control (control_node - terminal mode) ===")
        print("  Keep this terminal focused when pressing keys:")
        print("  Left / Right Arrows : Move ship (LEFT / RIGHT)")
        print("  SPACE               : Shoot / Start game (SHOOT)")
        print("  Ctrl+C              : Exit control_node\n")
        try:
            tty.setcbreak(stdin_fd)
            while not rospy.is_shutdown():
                key = self._read_terminal_key(stdin_fd, timeout=0.1)
                if not key:
                    continue
                if key in self.ARROW_MAP:
                    cmd = self.ARROW_MAP[key]
                elif key == " ":
                    cmd = "SHOOT"
                else:
                    continue
                self.control_pub.publish(String(data=cmd))
                rospy.loginfo("Published command: %s", cmd)
        except KeyboardInterrupt:
            rospy.loginfo("Shutting down control_node.")
        finally:
            termios.tcsetattr(stdin_fd, termios.TCSADRAIN, saved_termios)

    def run(self) -> None:
        """Start pynput listener, or fall back to unbuffered terminal capture."""
        if not self._run_pynput():
            self._run_terminal()


def main() -> None:
    try:
        node = ControlNode()
        node.run()
    except rospy.ROSInterruptException:
        pass
    except termios.error as exc:
        print(
            f"control_node requires either pynput or an interactive terminal: {exc}",
            file=sys.stderr,
        )
    except Exception as exc:
        print(f"control_node error: {exc}", file=sys.stderr)


if __name__ == "__main__":
    main()
