\# AI Virtual Steering Wheel 🚗🖐️



A computer-vision-based virtual steering wheel that allows you to control a racing game using your hands in front of a webcam.



The project uses MediaPipe hand tracking to detect both hands, determine whether they are open or closed, calculate the angle between the wrists, and convert those gestures into keyboard controls.



\---



\## ✨ Features



\- 🖐️ Real-time two-hand tracking

\- ✊ Fist/open-hand gesture detection

\- 🎮 Keyboard control using `pynput`

\- 🚗 Virtual steering using wrist angle

\- 🎯 3-second steering calibration

\- 📐 Configurable steering dead zone

\- 🌀 Smooth steering interpolation

\- ⚡ Gradual acceleration and braking

\- 📊 Real-time FPS counter

\- 🎯 Hand confidence indicator

\- 🖥️ On-screen steering wheel HUD

\- 🚘 Speedometer HUD

\- 🟢 Camera/tracking/controller status indicators

\- ⚠️ Low-light warning

\- ⚠️ Low-confidence warning

\- 🛑 One-hand safety pause

\- 🛑 Automatic key release when hands disappear

\- 📷 Webcam failure detection

\- 🔒 Safe shutdown and keyboard release



\---



\## 🧠 How It Works



The webcam captures your hands in real time.



MediaPipe detects the hand landmarks and provides 21 landmarks for each detected hand.



The application then:



1\. Detects the left and right hands.

2\. Determines whether each hand is open or closed.

3\. Tracks the wrist position of both hands.

4\. Calculates the angle between the wrists.

5\. Applies the calibration offset.

6\. Applies a steering dead zone.

7\. Smooths the steering movement.

8\. Converts the gestures into keyboard commands.

9\. Displays the current state using an OpenCV HUD.



\---



\## 🎮 Gesture Controls



| Gesture | Action | Keyboard |

|---|---|---|

| ✊ Left + ✊ Right | Accelerate | ↑ Up |

| 🖐️ Left + 🖐️ Right | Brake | ↓ Down |

| Both hands tilted left | Steer left | ← Left |

| Both hands tilted right | Steer right | → Right |

| Only one hand visible | Safety pause | Keys released |

| No hands visible | Safety stop | Keys released |

| Q | Exit application | — |



\---



\## 🎯 Calibration



When the application starts, it performs a 3-second calibration.



During calibration:



1\. Show both hands to the webcam.

2\. Hold your hands in your normal straight steering position.

3\. Keep them still for approximately 3 seconds.

4\. The application records your natural wrist angle.

5\. That angle becomes the steering zero position.



This allows the system to compensate for different camera positions and user sitting positions.



\---



\## 📊 HUD



The application displays:



\- FPS

\- Left hand state

\- Right hand state

\- Hand confidence

\- Steering angle

\- Calibration status

\- Current action

\- Warning messages

\- Camera status

\- Tracking status

\- Controller status

\- Steering wheel visualization

\- Speedometer



Example:



```text

AI VIRTUAL STEERING WHEEL



FPS: 30.2

Left: OPEN

Right: OPEN

Confidence: 94.5%

Steering: 3.2 deg



CALIBRATED



ACTION: BRAKE

