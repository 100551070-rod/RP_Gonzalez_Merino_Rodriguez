#!/usr/bin/env python3
"""Main ROS1 game node implementing Welcome, Game, and Final phases."""

from __future__ import annotations

import queue
import random
import sys
import time
from typing import List

import rospy
from game_msgs.msg import GameUserMsg
from std_msgs.msg import Int64, String

from game_pr import (
    Alien,
    Bullet,
    GameConfig,
    GameDisplay,
    GameRenderer,
    PlayerShip,
    SpriteManager,
)


class GameNode:
    """Encapsulates ROS1 communication, game state, and the three game phases."""

    def __init__(self) -> None:
        rospy.init_node("game_node", anonymous=False)

        # Thread-safe queues bridge ROS subscriber threads to the Tkinter main thread.
        self._user_queue: queue.Queue[GameUserMsg] = queue.Queue()
        self._command_queue: queue.Queue[str] = queue.Queue()

        # Player identity encapsulated inside the class.
        self.user_name: str = ""
        self.username: str = ""
        self.user_age: int = 0
        self.user_received: bool = False

        # Game state encapsulated inside the class.
        self.start_requested: bool = False
        self.quit_requested: bool = False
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
        self.current_phase: str = "init"

        # Display and renderer from the reusable game_pr package.
        self.display = GameDisplay(
            width=GameConfig.WIDTH,
            height=GameConfig.HEIGHT,
            title="Space Invaders - ROS1",
        )
        self.renderer = GameRenderer(self.display.canvas)
        self.display.set_click_handler(self._on_canvas_click)

        # ROS1 subscribers and publisher.
        self.user_sub = rospy.Subscriber(
            "/user_information", GameUserMsg, self._user_info_callback
        )
        self.control_sub = rospy.Subscriber(
            "/keyboard_control", String, self._keyboard_callback
        )
        self.result_pub = rospy.Publisher(
            "/result_information", Int64, queue_size=10, latch=True
        )

        rospy.loginfo("game_node initialized and subscribed to /user_information and /keyboard_control.")

    def _user_info_callback(self, msg: GameUserMsg) -> None:
        self._user_queue.put(msg)

    def _keyboard_callback(self, msg: String) -> None:
        self._command_queue.put(msg.data.strip().upper())

    def _on_canvas_click(self, x: int, y: int) -> None:
        if self.current_phase == "welcome" and self.user_received:
            x1, y1, x2, y2 = GameConfig.WELCOME_BTN_BOUNDS
            if x1 <= x <= x2 and y1 <= y <= y2:
                self.start_requested = True
        elif self.current_phase == "final":
            x1, y1, x2, y2 = GameConfig.FINAL_EXIT_BTN_BOUNDS
            if x1 <= x <= x2 and y1 <= y <= y2:
                self.display.close()

    def _consume_user_info(self) -> None:
        while not self._user_queue.empty():
            msg = self._user_queue.get_nowait()
            self.user_name = msg.name
            self.username = msg.username
            self.user_age = int(msg.age)
            self.user_received = True
            rospy.loginfo(
                "Received player info: name='%s', username='%s', age=%d.",
                self.user_name,
                self.username,
                self.user_age,
            )

    def _reset_wave(self) -> None:
        self.aliens = SpriteManager.create_wave()
        self.alien_direction = 1
        self.alien_shot_timer = 0.8

    def _reset_game_state(self) -> None:
        self.score = 0
        self.wave = 1
        self.player.x = GameConfig.WIDTH / 2
        self.player.y = float(GameConfig.PLAYER_INITIAL_Y)
        self.player_bullets.clear()
        self.alien_bullets.clear()
        self.fire_cooldown = 0.0
        self._reset_wave()

    def _apply_command(self, command: str) -> bool:
        """Apply a single movement or action command. Return False if QUIT was requested."""
        if command == "LEFT":
            self.player.x -= GameConfig.PLAYER_STEP
        elif command == "RIGHT":
            self.player.x += GameConfig.PLAYER_STEP
        elif command == "UP":
            self.player.y -= GameConfig.PLAYER_STEP
        elif command == "DOWN":
            self.player.y += GameConfig.PLAYER_STEP
        elif command == "SHOOT":
            if self.fire_cooldown <= 0.0:
                self.player_bullets.append(Bullet(self.player.x, self.player.y))
                self.fire_cooldown = GameConfig.FIRE_COOLDOWN
        elif command == "QUIT":
            rospy.loginfo("QUIT command received during game phase.")
            return False

        self.player.x = max(
            GameConfig.PLAYER_MIN_X, min(GameConfig.PLAYER_MAX_X, self.player.x)
        )
        self.player.y = max(
            float(GameConfig.PLAYER_MIN_Y),
            min(float(GameConfig.PLAYER_MAX_Y), self.player.y),
        )
        return True

    def _step_physics(self, dt: float) -> bool:
        """Advance aliens, bullets, and collisions by dt seconds. Return False on game over."""
        self.fire_cooldown = max(0.0, self.fire_cooldown - dt)

        speed = min(
            165.0,
            48.0 + (self.wave - 1) * 16.0 + (45 - len(self.aliens)) * 0.65,
        )
        next_left = min(alien.x for alien in self.aliens) + self.alien_direction * speed * dt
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

        player_left = self.player.x - self.player.width / 2
        for alien in self.aliens:
            if alien.y + GameConfig.ALIEN_HEIGHT >= GameConfig.HEIGHT - 30:
                return False
            if SpriteManager.overlaps(
                alien.x,
                alien.y,
                GameConfig.ALIEN_WIDTH,
                GameConfig.ALIEN_HEIGHT,
                player_left,
                self.player.y,
                self.player.width,
                self.player.height,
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
                self.score += 10
            elif bullet.y > 0:
                remaining_bullets.append(bullet)
        self.player_bullets = remaining_bullets

        if not self.aliens:
            self.wave += 1
            self.player_bullets.clear()
            self.alien_bullets.clear()
            self._reset_wave()
            rospy.loginfo("Wave %d started! Current score: %d", self.wave, self.score)

        self.alien_shot_timer -= dt
        if self.alien_shot_timer <= 0.0 and self.aliens:
            shooter = random.choice(self.aliens)
            self.alien_bullets.append(
                Bullet(
                    shooter.x + GameConfig.ALIEN_WIDTH / 2,
                    shooter.y + GameConfig.ALIEN_HEIGHT,
                )
            )
            self.alien_shot_timer = max(0.45, random.uniform(1.15, 2.0) / self.wave)

        remaining_alien_bullets: List[Bullet] = []
        for bullet in self.alien_bullets:
            bullet.y += (245.0 + self.wave * 22.0) * dt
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
        """Phase 1: Receive player info and greet the player before starting."""
        self.current_phase = "welcome"
        self.start_requested = False
        rospy.loginfo("Welcome phase started.")
        rate = rospy.Rate(60)

        while not rospy.is_shutdown() and self.display.is_open():
            self._consume_user_info()

            while not self._command_queue.empty():
                cmd = self._command_queue.get_nowait()
                if cmd == "QUIT":
                    self.quit_requested = True
                    return False
                if self.user_received and cmd in ("START", "SHOOT"):
                    self.start_requested = True

            self.renderer.draw_welcome_screen(
                self.stars, self.user_name, self.user_received
            )
            self.display.update()

            if self.user_received and self.start_requested:
                return True

            rate.sleep()

        return False

    def game_phase(self) -> bool:
        """Phase 2: Run gameplay and process movement commands from /keyboard_control."""
        self.current_phase = "game"
        self._reset_game_state()
        rospy.loginfo("Game phase started.")

        # Drain any stale commands queued before gameplay began.
        while not self._command_queue.empty():
            self._command_queue.get_nowait()

        rate = rospy.Rate(60)
        last_time = time.perf_counter()

        while not rospy.is_shutdown() and self.display.is_open():
            now = time.perf_counter()
            dt = min(now - last_time, 0.05)
            last_time = now

            while not self._command_queue.empty():
                cmd = self._command_queue.get_nowait()
                if not self._apply_command(cmd):
                    return True

            if not self._step_physics(dt):
                rospy.loginfo("Game over condition detected. Score: %d", self.score)
                return True

            self.renderer.draw_game_screen(
                self.stars,
                self.player,
                self.aliens,
                self.player_bullets,
                self.alien_bullets,
                self.score,
                self.wave,
                self.user_name,
            )
            self.display.update()
            rate.sleep()

        return False

    def final_phase(self) -> None:
        """Phase 3: Calculate final score, publish it, and display the final screen."""
        self.current_phase = "final"
        rospy.loginfo("Final phase reached, calculating score.")

        final_score = int(self.score)
        self.result_pub.publish(Int64(data=final_score))
        rospy.loginfo(
            "Published final score (%d) to /result_information for @%s.",
            final_score,
            self.username,
        )

        rate = rospy.Rate(30)
        while not rospy.is_shutdown() and self.display.is_open():
            while not self._command_queue.empty():
                cmd = self._command_queue.get_nowait()
                if cmd == "QUIT":
                    self.display.close()
                    return

            self.renderer.draw_final_screen(
                self.stars,
                final_score,
                self.wave,
                self.user_name,
                self.username,
                self.user_age,
            )
            self.display.update()
            rate.sleep()

    def run(self) -> None:
        """Execute Welcome -> Game -> Final phases sequentially."""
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
