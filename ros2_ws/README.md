# ROS2 Workspace — `robot_info2` & `robot_info_msgs` (EXTRA)

ROS2 Foxy workspace containing:
- `robot_info2`: Listener package (`robot_info2/robot_info2_node.py`, node `info_ros2_node`) receiving `/keyboard_control` (`std_msgs/String`) from ROS1 via `ros1_bridge`.
- `robot_info_msgs` *(EXTRA +1pt)*: Custom ROS2 interfaces mirroring ROS1 `robotinfo_msgs`, with `mapping_rules.yaml` for bridging custom messages and services via `ros1_bridge` built from source.

---

## 1. Standard Build & Binary `ros1_bridge`

```bash
source /opt/ros/foxy/setup.bash
colcon build --packages-select robot_info2 robot_info_msgs
source install/setup.bash
```

### Run Bridge, Listener Node, and Record Bag (`robot_info2.bag`)

- **Terminal A (Bridge):**
  ```bash
  source /opt/ros/noetic/setup.bash
  source /opt/ros/foxy/setup.bash
  ros2 run ros1_bridge dynamic_bridge --bridge-all-topics
  ```

- **Terminal B (ROS2 Listener Node):**
  ```bash
  source /opt/ros/foxy/setup.bash
  source install/setup.bash
  ros2 run robot_info2 robot_info2_node
  ```

- **Terminal C (Record Rosbag):**
  ```bash
  source /opt/ros/foxy/setup.bash
  ros2 bag record -o robot_info2.bag /keyboard_control
  ```

To inspect/replay the recorded bag later:
```bash
ros2 bag info robot_info2.bag
ros2 bag play robot_info2.bag
```

---

## 2. EXTRA (+1pt): Build `ros1_bridge` from Source for Custom `msg` & `srv`

1. Build ROS1 (`catkin_ws`) and ROS2 custom messages (`robot_info_msgs`) first.
2. Clone `ros1_bridge` (Foxy branch) into a separate bridge workspace (e.g., `~/bridge_ws/src`):
   ```bash
   mkdir -p ~/bridge_ws/src
   cd ~/bridge_ws/src
   git clone -b foxy https://github.com/ros2/ros1_bridge.git
   ```
3. In a **clean shell**, source BOTH workspaces so `ros1_bridge` detects `robotinfo_msgs` (ROS1), `robot_info_msgs` (ROS2), and `mapping_rules.yaml`:
   ```bash
   source /opt/ros/noetic/setup.bash
   source ~/ros2_final_project/catkin_ws/devel/setup.bash
   source /opt/ros/foxy/setup.bash
   source ~/ros2_final_project/ros2_ws/install/setup.bash

   cd ~/bridge_ws
   colcon build --symlink-install --packages-select ros1_bridge --cmake-force-configure
   ```
4. Verify custom interfaces are mapped and run the bridge:
   ```bash
   source ~/bridge_ws/install/setup.bash
   ros2 run ros1_bridge dynamic_bridge --print-pairs | grep -i robot
   ros2 run ros1_bridge dynamic_bridge --bridge-all-topics
   ```
   Topics like `/user_information` (`GameUserMsg`) and services `/difficulty` and `/user_score` will now bridge between ROS1 and ROS2.
