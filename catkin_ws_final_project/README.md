# Space Invaders — ROS1 Part I (Option 1: Detailed Package Structure)

A modular ROS1 implementation of Space Invaders structured using Option 1 (Detailed Package Structure) 

---

## Package Structure


catkin_ws_final_project/
├── README.md
└── src/
    ├── game_msgs/
    │   ├── msg/
    │   │   └── GameUserMsg.msg
    │   ├── CMakeLists.txt
    │   └── package.xml
    └── game_pr/
        ├── scripts/
        │   ├── info_user_node.py
        │   ├── game_node.py
        │   ├── control_node.py
        │   └── result_node.py
        ├── src/
        │   └── game_pr/
        │       ├── __init__.py
        │       ├── display.py
        │       ├── sprites.py
        │       └── renderer.py
        ├── CMakeLists.txt
        ├── package.xml
        └── setup.py
```

## PYNPUT install needed for this execution

## Running the System (Terminal Commands)

Open 5 terminals and run:

1. Terminal 1 — ROS Master:

   roscore
   

2. Terminal 2 — Result Node (`result_game_node`):

   rosrun game_pr result_node.py

3. Terminal 3 — Main Game Node (`game_node`):

   rosrun game_pr game_node.py

4. Terminal 4 — Keyboard Control Node (`control_node`):
   
   rosrun game_pr control_node.py
   

5. Terminal 5 — Player Info Node (`info_user_node`):
  
   rosrun game_pr info_user_node.py
   


