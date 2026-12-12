#!/usr/bin/env python3

from __future__ import annotations

import sys
import threading

import rospy
from game_msgs.msg import GameUserMsg
from std_msgs.msg import Int64


class ResultGameNode:

    def __init__(self) -> None:
        rospy.init_node("result_game_node", anonymous=False)
        self._lock = threading.Lock()

        self.name: str = ""
        self.username: str = ""
        self.age: int = 0
        self.final_score: int = 0

        self.user_received: bool = False
        self.score_received: bool = False
        self.result_displayed: bool = False

        self.user_sub = rospy.Subscriber(
            "/user_information", GameUserMsg, self._user_info_callback
        )
        self.result_sub = rospy.Subscriber(
            "/result_information", Int64, self._result_info_callback
        )

        rospy.loginfo(
            "result_game_node initialized. Waiting for /user_information and /result_information..."
        )

    def _user_info_callback(self, msg: GameUserMsg) -> None:
        with self._lock:
            self.name = msg.name
            self.username = msg.username
            self.age = int(msg.age)
            self.user_received = True
            rospy.loginfo(
                "Received player information: name='%s', username='%s', age=%d.",
                self.name,
                self.username,
                self.age,
            )
            self._try_display_result()

    def _result_info_callback(self, msg: Int64) -> None:
        with self._lock:
            self.final_score = int(msg.data)
            self.score_received = True
            rospy.loginfo("Received final score: %d.", self.final_score)
            self._try_display_result()

    def _try_display_result(self) -> None:
        if self.user_received and self.score_received and not self.result_displayed:
            self.result_displayed = True
            banner = (
                "\n========================================\n"
                "           FINAL GAME RESULT\n"
                "========================================\n"
                f"  Player      : {self.name}\n"
                f"  Username    : {self.username}\n"
                f"  Age         : {self.age}\n"
                f"  Final Score : {self.final_score}\n"
                "========================================\n"
            )
            print(banner, flush=True)
            rospy.loginfo(
                "Final result for username '%s': %d points.",
                self.username,
                self.final_score,
            )

    def run(self) -> None:
        rospy.spin()


def main() -> None:
    try:
        node = ResultGameNode()
        node.run()
    except rospy.ROSInterruptException:
        pass
    except Exception as exc:
        print(f"result_game_node error: {exc}", file=sys.stderr)


if __name__ == "__main__":
    main()
