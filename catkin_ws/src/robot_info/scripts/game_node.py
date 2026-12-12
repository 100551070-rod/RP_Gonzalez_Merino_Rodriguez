#!/usr/bin/env python3
"""Main ROS1 game node implementing Welcome/Game/Final phases, services, and parameters."""

from __future__ import annotations

import queue
import random
import sys
import threading
import time
from typing import List

import rospy
from robotinfo_msgs.msg import GameUserMsg
from robotinfo_msgs.srv import (
    GetUserScore,
    GetUserScoreResponse,
    SetGameDifficulty,
    SetGameDifficultyResponse,
)
from std_msgs.msg import Int64, String

from robot_info import (
    Alien,
    Bullet,
    GameConfig,
    GameDisplay,
    GameRenderer,
    PlayerShip,
    SpriteManager,
)


class GameNode:
    """Encapsulates ROS1 topics, services, parameters, and the three game phases."""

    def __init__(self) -> None:
        rospy.init_node("game_node", anonymous=False)

        self._state_lock = threading.Lock()
        self._user_queue: queue.Queue[GameUserMsg] = queue.Queue()
        self._command_queue: queue.Queue[str] = queue.Queue()

        # Player identity encapsulated inside the class.
        self.user_name: str = ""
        self.username: str = ""
        self.user_age: int = 0
        self.user_received: bool = False

        # Game state encapsulated inside the class.
        self.current_phase: str = "phase1"
        self.difficulty: str = "medium"
        self.color_id: int = GameConfig.DEFAULT_PLAYER_COLOR_ID
        self.start_requested: bool = False
        self.score: int = 0
        self.wave: int = 1
        self.player = PlayerShip(
            x=GameConfig.WIDTH / 2,
            y=float(GameConfig.PLAYER_INITIAL_Y),
        )
        self.stars = SpriteManager.create_stars()
        self.aliens: List[Alien] = []
        self.player_bullets: List[Bullet] = []
        self.alien_bullets: List[Bullet] = []
        self.alien_direction: int = 1
        self.fire_cooldown: float = 0.0
        self.alien_shot_timer: float = 0.8

        # Initialize ROS1 parameters on game_node if not already provided by launch file.
        if not rospy.has_param("~user_name"):
            rospy.set_param("~user_name", "")
        if not rospy.has_param("~change_player_color"):
            rospy.set_param("~change_player_color", GameConfig.DEFAULT_PLAYER_COLOR_ID)
        rospy.set_param("~screen_param", "phase1")
        self.color_id = self._read_color_param()

        # Display and renderer from the reusable robot_info package.
        self.display = GameDisplay(
            width=GameConfig.WIDTH,
            height=GameConfig.HEIGHT,
            title="Space Invaders - ROS1 + ROS2",
        )
        self.renderer = GameRenderer(self.display.canvas)
        self.display.set_click_handler(self._on_canvas_click)

        # ROS1 subscribers, publisher, and services.
        self.user_sub = rospy.Subscriber(
            "/user_information", GameUserMsg, self._user_info_callback
        )
        self.control_sub = rospy.Subscriber(
            "/keyboard_control", String, self._keyboard_callback
        )
        self.result_pub = rospy.Publisher(
            "/result_information", Int64, queue_size=10, latch=True
        )
        self.score_srv = rospy.Service(
            "/user_score", GetUserScore, self._handle_get_user_score
        )
        self.difficulty_srv = rospy.Service(
            "/difficulty", SetGameDifficulty, self._handle_set_difficulty
        )

        rospy.loginfo(
            "game_node initialized with services /user_score and /difficulty, "
            "and parameters ~user_name, ~change_player_color, ~screen_param."
        )

    def _read_color_param(self) -> int:
        """Read ~change_player_color parameter safely (1=Red, 2=Purple, 3=Blue)."""
        try:
            val = int(rospy.get_param("~change_player_color", GameConfig.DEFAULT_PLAYER_COLOR_ID))
        except (TypeError, ValueError):
            return GameConfig.DEFAULT_PLAYER_COLOR_ID
        if val in GameConfig.PLAYER_COLOR_PALETTES:
            return val
        return GameConfig.DEFAULT_PLAYER_COLOR_ID

    def _compute_score_percentage(self) -> int:
        """Calculate score as an integer percentage (0..100) relative to waves played."""
        max_possible = max(1, self.wave) * GameConfig.MAX_WAVE_SCORE
        pct = int(round((self.score * 100.0) / max_possible))
        return max(0, min(100, pct))

    def _handle_get_user_score(
        self, req: GetUserScore._request_class
    ) -> GetUserScoreResponse:
        """Service handler for /user_score returning the percentage score."""
        with self._state_lock:
            active_username = self.username
            percentage = self._compute_score_percentage()

        if active_username and req.username != active_username:
            rospy.logwarn(
                "/user_score requested for '%s', but current player is '%s'. Returning 0%%.",
                req.username,
                active_username,
            )
            return GetUserScoreResponse(score=0)

        rospy.loginfo(
            "/user_score service called for '%s' -> returning %d%%.",
            req.username,
            percentage,
        )
        return GetUserScoreResponse(score=percentage)

    def _handle_set_difficulty(
        self, req: SetGameDifficulty._request_class
    ) -> SetGameDifficultyResponse:
        """Service handler for /difficulty (allowed only during phase1)."""
        requested = req.change_difficulty.strip().lower()
        with self._state_lock:
            if self.current_phase != "phase1":
                rospy.logwarn(
                    "Rejected /difficulty='%s': only allowed in phase1 (current: %s).",
                    requested,
                    self.current_phase,
                )
                return SetGameDifficultyResponse(success=False)

            if requested not in GameConfig.DIFFICULTY_PRESETS:
                rospy.logwarn(
                    "Rejected /difficulty='%s': must be 'easy', 'medium', or 'hard'.",
                    requested,
                )
                return SetGameDifficultyResponse(success=False)

            self.difficulty = requested
            rospy.loginfo("Difficulty updated to '%s' in phase1.", self.difficulty)
            return SetGameDifficultyResponse(success=True)

    def _user_info_callback(self, msg: GameUserMsg) -> None:
        self._user_queue.put(msg)

    def _keyboard_callback(self, msg: String) -> None:
        self._command_queue.put(msg.data.strip().upper())

    def _on_canvas_click(self, x: int, y: int) -> None:
        with self._state_lock:
            phase = self.current_phase
            user_ready = self.user_received

        if phase == "phase1" and user_ready:
            x1, y1, x2, y2 = GameConfig.WELCOME_BTN_BOUNDS
            if x1 <= x <= x2 and y1 <= y <= y2:
                self.start_requested = True
        elif phase == "phase3":
            x1, y1, x2, y2 = GameConfig.FINAL_EXIT_BTN_BOUNDS
            if x1 <= x <= x2 and y1 <= y <= y2:
                self.display.close()

    def _consume_user_info(self) -> None:
        while not self._user_queue.empty():
            msg = self._user_queue.get_nowait()
            with self._state_lock:
                self.user_name = msg.name
                self.username = msg.username
                self.user_age = int(msg.age)
                self.user_received = True
            rospy.set_param("~user_name", self.user_name)
            rospy.loginfo(
                "Received player info: name='%s', username='%s', age=%d. Updated ~user_name.",
                self.user_name,
                self.username,
                self.user_age,
            )

    def _reset_wave(self) -> None:
        self.aliens = SpriteManager.create_wave()
        self.alien_direction = 1
        self.alien_shot_timer = 0.8

    def _reset_game_state(self) -> None:
        with self._state_lock:
            self.score = 0
            self.wave = 1
        self.player.x = GameConfig.WIDTH / 2
        self.player.y = float(GameConfig.PLAYER_INITIAL_Y)
        self.player_bullets.clear()
        self.alien_bullets.clear()
        self.fire_cooldown = 0.0
        self._reset_wave()

    def _apply_command(self, command: str) -> None:
        """Apply Left, Right, or Shoot command from /keyboard_control."""
        if command == "LEFT":
            self.player.x -= GameConfig.PLAYER_STEP
        elif command == "RIGHT":
            self.player.x += GameConfig.PLAYER_STEP
        elif command == "SHOOT":
            if self.fire_cooldown <= 0.0:
                self.player_bullets.append(Bullet(self.player.x, self.player.y))
                self.fire_cooldown = GameConfig.FIRE_COOLDOWN

        self.player.x = max(
            GameConfig.PLAYER_MIN_X, min(GameConfig.PLAYER_MAX_X, self.player.x)
        )

    def _step_physics(self, dt: float) -> bool:
        """Advance aliens, bullets, and collisions by dt seconds. Return False on game over."""
        self.fire_cooldown = max(0.0, self.fire_cooldown - dt)
        with self._state_lock:
            speed_mult, shot_mult, bullet_mult = GameConfig.DIFFICULTY_PRESETS[
                self.difficulty
            ]
            current_wave = self.wave

        speed = min(
            210.0,
            (48.0 + (current_wave - 1) * 16.0 + (45 - len(self.aliens)) * 0.65)
            * speed_mult,
        )
        next_left = (
            min(alien.x for alien in self.aliens) + self.alien_direction * speed * dt
        )
        next_right = (
            max(alien.x + GameConfig.ALIEN_WIDTH for alien in self.aliens)
            + self.alien_direction * speed * dt
        )
        if next_left < 24 or next_right > GameConfig.WIDTH - 24:
            self.alien_direction *= -1
            for alien in self.aliens:
                alien.y += 18.0
        else:
            for alien in self.aliens:
                alien.x += self.alien_direction * speed * dt

        if any(
            alien.y + GameConfig.ALIEN_HEIGHT >= self.player.y for alien in self.aliens
        ):
            return False

        remaining_bullets: List[Bullet] = []
        for bullet in self.player_bullets:
            bullet.y -= GameConfig.PLAYER_BULLET_SPEED * dt
            hit = next(
                (
                    alien
                    for alien in self.aliens
                    if SpriteManager.overlaps(
                        bullet.x - 3,
                        bullet.y - 9,
                        6,
                        12,
                        alien.x,
                        alien.y,
                        GameConfig.ALIEN_WIDTH,
                        GameConfig.ALIEN_HEIGHT,
                    )
                ),
                None,
            )
            if hit is not None:
                self.aliens.remove(hit)
                with self._state_lock:
                    self.score += GameConfig.POINTS_PER_ALIEN
            elif bullet.y > 0:
                remaining_bullets.append(bullet)
        self.player_bullets = remaining_bullets

        if not self.aliens:
            with self._state_lock:
                self.wave += 1
                current_wave = self.wave
                current_score = self.score
            self.player_bullets.clear()
            self.alien_bullets.clear()
            self._reset_wave()
            rospy.loginfo("Wave %d started! Current score: %d", current_wave, current_score)

        self.alien_shot_timer -= dt
        if self.alien_shot_timer <= 0.0 and self.aliens:
            shooter = random.choice(self.aliens)
            self.alien_bullets.append(
                Bullet(
                    shooter.x + GameConfig.ALIEN_WIDTH / 2,
                    shooter.y + GameConfig.ALIEN_HEIGHT,
                )
            )
            base_interval = random.uniform(1.15, 2.0) / max(1, current_wave)
            self.alien_shot_timer = max(0.35, base_interval * shot_mult)

        player_left = self.player.x - self.player.width / 2
        remaining_alien_bullets: List[Bullet] = []
        for bullet in self.alien_bullets:
            bullet.y += (245.0 + current_wave * 22.0) * bullet_mult * dt
            if SpriteManager.overlaps(
                bullet.x - 3,
                bullet.y - 8,
                6,
                12,
                player_left,
                self.player.y,
                self.player.width,
                self.player.height,
            ):
                return False
            if bullet.y < GameConfig.HEIGHT:
                remaining_alien_bullets.append(bullet)
        self.alien_bullets = remaining_alien_bullets

        return True

    def welcome_phase(self) -> bool:
        """Phase 1 (phase1): Receive user info, allow /difficulty changes, wait to start."""
        with self._state_lock:
            self.current_phase = "phase1"
        rospy.set_param("~screen_param", "phase1")
        self.start_requested = False
        rospy.loginfo("Welcome phase started (screen_param='phase1').")

        rate = rospy.Rate(60)
        frame_count = 0

        while not rospy.is_shutdown() and self.display.is_open():
            self._consume_user_info()

            if frame_count % 15 == 0:
                self.color_id = self._read_color_param()
            frame_count += 1

            while not self._command_queue.empty():
                cmd = self._command_queue.get_nowait()
                if self.user_received and cmd in ("START", "SHOOT"):
                    self.start_requested = True

            with self._state_lock:
                diff = self.difficulty
                name = self.user_name
                ready = self.user_received

            self.renderer.draw_welcome_screen(
                self.stars, name, ready, diff, self.color_id
            )
            self.display.update()

            if ready and self.start_requested:
                return True

            rate.sleep()

        return False

    def game_phase(self) -> bool:
        """Phase 2 (phase2): Run gameplay and process LEFT/RIGHT/SHOOT commands."""
        with self._state_lock:
            self.current_phase = "phase2"
        rospy.set_param("~screen_param", "phase2")
        self._reset_game_state()
        rospy.loginfo("Game phase started (screen_param='phase2').")

        while not self._command_queue.empty():
            self._command_queue.get_nowait()

        rate = rospy.Rate(60)
        last_time = time.perf_counter()
        frame_count = 0

        while not rospy.is_shutdown() and self.display.is_open():
            now = time.perf_counter()
            dt = min(now - last_time, 0.05)
            last_time = now

            if frame_count % 15 == 0:
                self.color_id = self._read_color_param()
            frame_count += 1

            while not self._command_queue.empty():
                cmd = self._command_queue.get_nowait()
                self._apply_command(cmd)

            if not self._step_physics(dt):
                rospy.loginfo("Game over condition detected. Score: %d", self.score)
                return True

            with self._state_lock:
                score_val = self.score
                wave_val = self.wave
                diff = self.difficulty
                name = self.user_name

            self.renderer.draw_game_screen(
                self.stars,
                self.player,
                self.aliens,
                self.player_bullets,
                self.alien_bullets,
                score_val,
                wave_val,
                name,
                diff,
                self.color_id,
            )
            self.display.update()
            rate.sleep()

        return False

    def final_phase(self) -> None:
        """Phase 3 (phase3): Calculate score, publish /result_information, serve /user_score."""
        with self._state_lock:
            self.current_phase = "phase3"
            final_score = int(self.score)
            percentage = self._compute_score_percentage()
            wave_val = self.wave
            name = self.user_name
            uname = self.username
            age = self.user_age

        rospy.set_param("~screen_param", "phase3")
        rospy.loginfo("Final phase reached, calculating score (screen_param='phase3').")

        self.result_pub.publish(Int64(data=final_score))
        rospy.loginfo(
            "Published final score (%d, %d%%) to /result_information for @%s.",
            final_score,
            percentage,
            uname,
        )

        rate = rospy.Rate(30)
        while not rospy.is_shutdown() and self.display.is_open():
            self.renderer.draw_final_screen(
                self.stars,
                final_score,
                percentage,
                wave_val,
                name,
                uname,
                age,
            )
            self.display.update()
            rate.sleep()

    def run(self) -> None:
        """Execute Phase 1 -> Phase 2 -> Phase 3 sequentially."""
        try:
            if not self.welcome_phase():
                return
            if not self.game_phase():
                return
            self.final_phase()
        finally:
            self.display.close()


def main() -> None:
    try:
        node = GameNode()
        node.run()
    except rospy.ROSInterruptException:
        pass
    except Exception as exc:
        print(f"game_node error: {exc}", file=sys.stderr)


if __name__ == "__main__":
    main()
