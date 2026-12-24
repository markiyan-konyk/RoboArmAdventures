# 6. Break it

The arm reaches a point in the picture even when parts of it don't work. It isn't told what's broken.

## On the screen

```
build/touch
```

The window shows what the webcam sees. The hand goes to the red ball, or in front of it: the picture is flat. Keys **1 to 6** break a joint, or mend it: base, shoulder, elbow, forearm, wrist, tool.
Or break some from the start: `build/touch shoulder wrist`.

## For real

1. Put a bright cube in the gripper, and the webcam anywhere in front of the arm.
2. In two terminals:

   ```
   build/touch --real
   ```
   ```
   source venv/bin/activate
   python vision/touch.py
   ```
3. Click on the cube, then anywhere else. The arm brings the cube there.
4. Break something. Keys 1 to 6 in the arm's window are the gentle way: that joint stops listening.
   Unplugging works too, but only the base, forearm, wrist or tool.
   **Never unplug just one servo of the shoulder or elbow**: the other one can't hold the arm alone.
5. Click again.
