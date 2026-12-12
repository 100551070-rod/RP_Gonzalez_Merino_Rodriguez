# ROS1 Workspace — `robot_info` & `robotinfo_msgs`

ROS1 Noetic implementation (Option 1 detailed package structure) combining Part I (Publishers/Subscribers/Custom Msg) and Part II (Services/Parameters/Launcher).

---

## Dependencies

```bash
sudo apt update
sudo apt install -y python3-tk python3-pynput xterm
```

---

## Build

```bash
source /opt/ros/noetic/setup.bash
chmod +x src/robot_info/scripts/*.py
cd src && catkin_init_workspace && cd ..
catkin_make
source devel/setup.bash
```

---

## Run with Launch File (`robot_info.launch`)

```bash
source devel/setup.bash
roslaunch robot_info robot_info.launch
```

## Run Nodes Individually (5 Terminals)

Source `devel/setup.bash` in each terminal:

1. `roscore`
2. `rosrun robot_info result_node.py`
3. `rosrun robot_info game_node.py`
4. `rosrun robot_info control_node.py` (uses `←`, `→`, and `SPACE`)
5. `rosrun robot_info info_user_node.py`

---

## Services & Parameters

- **Parameters on `game_node`:**
  - `/game_node/user_name` (`string`)
  - `/game_node/change_player_color` (`int64`: `1`=Red, `2`=Purple, `3`=Blue)
  - `/game_node/screen_param` (`string`: `phase1`, `phase2`, `phase3`)
- **Services on `game_node`:**
  - `/difficulty` (`robotinfo_msgs/SetGameDifficulty`): `"easy"`, `"medium"`, `"hard"` (valid only in `phase1`).
  - `/user_score` (`robotinfo_msgs/GetUserScore`): returns score percentage (`int64`) for a `username`.
