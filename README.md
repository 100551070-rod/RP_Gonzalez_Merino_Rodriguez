# Space Invaders — ROS1 + ROS2 Final Project (Part II)

## Repository Structure

ros2_final_project/
├── README.md
├── catkin_ws/                     # ROS1 Workspace (Noetic)
│   ├── README.md
│   └── src/
│       ├── robotinfo_msgs/        # GameUserMsg.msg, GetUserScore.srv, SetGameDifficulty.srv
│       └── robot_info/            # Option 1 Python package + 4 nodes + robot_info.launch
└── ros2_ws/                       # ROS2 Workspace (Foxy)
    ├── README.md
    └── src/
        ├── robot_info2/           # robot_info2_node.py (info_ros2_node listener)
        └── robot_info_msgs/       # EXTRA (+1pt): ROS2 custom msg/srv + mapping_rules.yaml



## Running the Complete System

1. Terminal 1 — Launch all ROS1 nodes (`robot_info.launch`):

   roslaunch robot_info robot_info.launch

2. Terminal 2 — Start `ros1_bridge` (binary install, bridging `/keyboard_control`):

   ros2 run ros1_bridge dynamic_bridge --bridge-all-topics

3. Terminal 3 — Start ROS2 listener (`robot_info2_node.py` / `info_ros2_node`):
   
   ros2 run robot_info2 robot_info2_node
   

4. Terminal 4 — Record ROS2 rosbag (`robot_info2.bag`):
   For the first time:

      ros2 bag record -o robot_info2.bag /keyboard_control

   then we need to delete the folder and create a new one:

      rm -rf robot_info2.bag
      ros2 bag record -o robot_info2.bag /keyboard_control


  

## EXTRA (+1pt): Bridging Custom Messages & Services from Source

`ros2_ws/src/robot_info_msgs` defines `GameUserMsg.msg`, `GetUserScore.srv`, `SetGameDifficulty.srv`, and `mapping_rules.yaml` mapping ROS1 `robotinfo_msgs` ↔ ROS2 `robot_info_msgs`. 