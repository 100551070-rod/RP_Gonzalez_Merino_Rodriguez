#!/usr/bin/env python3
"""ROS1 node that collects user info and final score and queries /user_score service."""

from __future__ import annotations

import sys
import threading

import rospy
from robotinfo_msgs.msg import GameUserMsg
from robotinfo_msgs.srv import GetUserScore
from std_msgs.msg import Int64


class ResultGameNode:
    """Subscribes to /user_information & /result_information and calls /user_score."""

    def __init__(self) -> None:
        rospy.init_node("result_game_node", anonymous=False)
        self._lock = threading.Lock()
        self._ready_event = threading.Event()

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
            if self.user_received and self.score_received:
                self._ready_event.set()

    def _result_info_callback(self, msg: Int64) -> None:
        with self._lock:
            self.final_score = int(msg.data)
            self.score_received = True
            rospy.loginfo("Received final score: %d.", self.final_score)
            if self.user_received and self.score_received:
                self._ready_event.set()

    def _query_percentage_score(self, username: str) -> int:
        """Call game_node's /user_score service to obtain the percentage score."""
        rospy.wait_for_service("/user_score", timeout=5.0)
        client = rospy.ServiceProxy("/user_score", GetUserScore)
        response = client(username=username)
        return int(response.score)

    def _display_final_summary(self, percentage_score: int) -> None:
        banner = (
            "\n========================================\n"
            "           FINAL GAME RESULT\n"
            "========================================\n"
            f"  Player           : {self.name}\n"
            f"  Username         : {self.username}\n"
            f"  Age              : {self.age}\n"
            f"  Final Score      : {self.final_score}\n"
            f"  Percentage Score : {percentage_score}%\n"
            "========================================\n"
        )
        print(banner, flush=True)
        rospy.loginfo(
            "Final result for username '%s': %d points (%d%% from /user_score).",
            self.username,
            self.final_score,
            percentage_score,
        )

    def run(self) -> None:
        """Wait for both topics, query /user_score, print summary, and keep spinning."""
        while not rospy.is_shutdown():
            if self._ready_event.wait(timeout=0.5):
                with self._lock:
                    should_query = not self.result_displayed
                    uname = self.username
                    if should_query:
                        self.result_displayed = True
                if should_query:
                    try:
                        pct = self._query_percentage_score(uname)
                    except rospy.ROSException as exc:
                        rospy.logerr("Failed to call /user_score service: %s", exc)
                        pct = 0
                    self._display_final_summary(pct)
                break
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
