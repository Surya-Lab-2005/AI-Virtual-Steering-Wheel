import cv2
import mediapipe as mp
import math
import time
from pynput.keyboard import Controller, Key


# ============================================================
# CONFIGURATION
# ============================================================

MAX_STEERING = 25
DEAD_ZONE = 12

SMOOTHING_FACTOR = 0.20

ACCELERATION = 0.4
BRAKING = 0.8
FRICTION = 0.15

CALIBRATION_DURATION = 3.0

LOW_LIGHT_THRESHOLD = 45

# Confidence below this value produces a warning
LOW_CONFIDENCE_THRESHOLD = 0.50


# ============================================================
# KEYBOARD CONTROL
# ============================================================

keyboard = Controller()

held_keys = {
    "up": False,
    "down": False,
    "left": False,
    "right": False
}


def set_key_state(name, key, pressed):

    if pressed and not held_keys[name]:
        keyboard.press(key)
        held_keys[name] = True

    elif not pressed and held_keys[name]:
        keyboard.release(key)
        held_keys[name] = False


def release_all_keys():

    set_key_state("up", Key.up, False)
    set_key_state("down", Key.down, False)
    set_key_state("left", Key.left, False)
    set_key_state("right", Key.right, False)


# ============================================================
# HAND GESTURE DETECTION
# ============================================================

def is_hand_open(landmarks):

    finger_tips = [8, 12, 16, 20]
    finger_pips = [6, 10, 14, 18]

    extended_fingers = 0

    for tip, pip in zip(
        finger_tips,
        finger_pips
    ):

        if landmarks[tip].y < landmarks[pip].y:
            extended_fingers += 1

    return extended_fingers >= 3


# ============================================================
# STEERING ANGLE
# ============================================================

def calculate_steering_angle(
    left_wrist,
    right_wrist
):

    dx = right_wrist.x - left_wrist.x
    dy = right_wrist.y - left_wrist.y

    angle = math.degrees(
        math.atan2(dy, dx)
    )

    angle = max(
        -MAX_STEERING,
        min(
            MAX_STEERING,
            angle
        )
    )

    return angle


# ============================================================
# KEYBOARD MAPPING
# ============================================================

def update_keyboard(
    open_left,
    open_right,
    steering_angle
):

    both_closed = (
        not open_left
        and not open_right
    )

    both_open = (
        open_left
        and open_right
    )

    # Accelerate
    set_key_state(
        "up",
        Key.up,
        both_closed
    )

    # Brake
    set_key_state(
        "down",
        Key.down,
        both_open
    )

    # Left steering
    set_key_state(
        "left",
        Key.left,
        steering_angle < -DEAD_ZONE
    )

    # Right steering
    set_key_state(
        "right",
        Key.right,
        steering_angle > DEAD_ZONE
    )


# ============================================================
# HUD - STEERING WHEEL
# ============================================================

def draw_steering_wheel(
    frame,
    angle
):

    h, w = frame.shape[:2]

    center_x = w - 150
    center_y = h - 150

    radius = 90

    cv2.circle(
        frame,
        (center_x, center_y),
        radius,
        (255, 255, 255),
        5
    )

    cv2.circle(
        frame,
        (center_x, center_y),
        20,
        (255, 255, 255),
        3
    )

    visual_angle = math.radians(
        angle * 4
    )

    x = int(
        center_x
        + radius * math.sin(
            visual_angle
        )
    )

    y = int(
        center_y
        - radius * math.cos(
            visual_angle
        )
    )

    cv2.line(
        frame,
        (center_x, center_y),
        (x, y),
        (255, 255, 255),
        6
    )

    cv2.putText(
        frame,
        "STEERING",
        (
            center_x - 65,
            center_y + 125
        ),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (255, 255, 255),
        2
    )


# ============================================================
# HUD - SPEEDOMETER
# ============================================================

def draw_speedometer(
    frame,
    speed
):

    h, w = frame.shape[:2]

    center_x = 150
    center_y = h - 120

    radius = 80

    cv2.ellipse(
        frame,
        (center_x, center_y),
        (radius, radius),
        0,
        200,
        340,
        (255, 255, 255),
        5
    )

    needle_angle = math.radians(
        220 + (speed / 100) * 100
    )

    x = int(
        center_x
        + radius * math.cos(
            needle_angle
        )
    )

    y = int(
        center_y
        + radius * math.sin(
            needle_angle
        )
    )

    cv2.line(
        frame,
        (center_x, center_y),
        (x, y),
        (0, 255, 255),
        4
    )

    cv2.circle(
        frame,
        (center_x, center_y),
        8,
        (255, 255, 255),
        -1
    )

    cv2.putText(
        frame,
        f"{int(speed)}",
        (
            center_x - 25,
            center_y + 35
        ),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (255, 255, 255),
        2
    )

    cv2.putText(
        frame,
        "SPEED",
        (
            center_x - 30,
            center_y + 60
        ),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        (255, 255, 255),
        2
    )


# ============================================================
# HUD - STATUS BAR
# ============================================================

def draw_status_bar(
    frame,
    camera_ok,
    tracking_ok,
    controller_ok
):

    statuses = [
        ("CAMERA", camera_ok),
        ("TRACKING", tracking_ok),
        ("CONTROLLER", controller_ok)
    ]

    x = 20
    y = 145

    for name, status in statuses:

        dot_color = (
            (0, 255, 0)
            if status
            else (0, 0, 255)
        )

        cv2.circle(
            frame,
            (x, y),
            7,
            dot_color,
            -1
        )

        cv2.putText(
            frame,
            name,
            (x + 15, y + 6),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (255, 255, 255),
            1
        )

        x += 120


# ============================================================
# MEDIAPIPE
# ============================================================

mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils

hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=2,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5
)


# ============================================================
# CAMERA
# ============================================================

cap = cv2.VideoCapture(0)

if not cap.isOpened():

    print("ERROR: Could not open webcam.")

    hands.close()

    raise SystemExit


print(
    "AI Virtual Steering Wheel started."
)

print(
    "Press Q to quit."
)


# ============================================================
# SPEED
# ============================================================

speed = 0.0


# ============================================================
# STEERING
# ============================================================

current_angle = 0.0
target_angle = 0.0


# ============================================================
# CALIBRATION
# ============================================================

calibration_angle = 0.0

calibration_samples = []

calibrated = False

calibration_start = time.time()


# ============================================================
# FPS
# ============================================================

fps = 0.0

previous_frame_time = time.time()


# ============================================================
# CONFIDENCE
# ============================================================

left_confidence = 0.0
right_confidence = 0.0

average_confidence = 0.0


# ============================================================
# MAIN LOOP
# ============================================================

try:

    while True:

        # ====================================================
        # CAMERA FRAME
        # ====================================================

        success, frame = cap.read()

        if not success or frame is None:

            print(
                "ERROR: Webcam disconnected "
                "or frame unavailable."
            )

            release_all_keys()

            break


        # ====================================================
        # FPS CALCULATION
        # ====================================================

        current_time = time.time()

        frame_time = (
            current_time
            - previous_frame_time
        )

        previous_frame_time = current_time

        if frame_time > 0:

            instant_fps = (
                1.0 / frame_time
            )

            # Smooth FPS
            fps = (
                fps * 0.9
                + instant_fps * 0.1
            )


        # ====================================================
        # MIRROR IMAGE
        # ====================================================

        frame = cv2.flip(
            frame,
            1
        )


        # ====================================================
        # BRIGHTNESS CHECK
        # ====================================================

        gray = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2GRAY
        )

        brightness = gray.mean()

        low_light = (
            brightness
            < LOW_LIGHT_THRESHOLD
        )


        # ====================================================
        # RGB
        # ====================================================

        rgb_frame = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )


        # ====================================================
        # MEDIAPIPE
        # ====================================================

        results = hands.process(
            rgb_frame
        )


        # ====================================================
        # RESET HAND DATA
        # ====================================================

        left_hand = None
        right_hand = None

        left_confidence = 0.0
        right_confidence = 0.0


        # ====================================================
        # FIND HANDS + CONFIDENCE
        # ====================================================

        if (
            results.multi_hand_landmarks
            and results.multi_handedness
        ):

            for (
                hand_landmarks,
                handedness
            ) in zip(
                results.multi_hand_landmarks,
                results.multi_handedness
            ):

                mp_drawing.draw_landmarks(
                    frame,
                    hand_landmarks,
                    mp_hands.HAND_CONNECTIONS
                )

                classification = (
                    handedness.classification[0]
                )

                label = classification.label

                confidence = (
                    classification.score
                )


                if label == "Left":

                    left_hand = hand_landmarks

                    left_confidence = confidence


                elif label == "Right":

                    right_hand = hand_landmarks

                    right_confidence = confidence


        # ====================================================
        # AVERAGE CONFIDENCE
        # ====================================================

        detected_confidences = []

        if left_hand:

            detected_confidences.append(
                left_confidence
            )

        if right_hand:

            detected_confidences.append(
                right_confidence
            )


        if detected_confidences:

            average_confidence = (
                sum(detected_confidences)
                / len(detected_confidences)
            )

        else:

            average_confidence = 0.0


        # ====================================================
        # DEFAULT STATES
        # ====================================================

        tracking_ok = False

        detection_warning = ""

        action = "NO HANDS"

        open_left = False
        open_right = False

        steering_angle = current_angle


        # ====================================================
        # LOW LIGHT
        # ====================================================

        if low_light:

            detection_warning = (
                "WARNING: LOW LIGHT"
            )


        # ====================================================
        # BOTH HANDS
        # ====================================================

        if left_hand and right_hand:

            tracking_ok = True

            # -----------------------------------------------
            # CONFIDENCE WARNING
            # -----------------------------------------------

            if (
                average_confidence
                < LOW_CONFIDENCE_THRESHOLD
            ):

                detection_warning = (
                    "WARNING: LOW CONFIDENCE"
                )

            elif not low_light:

                detection_warning = ""


            # -----------------------------------------------
            # HAND STATE
            # -----------------------------------------------

            open_left = is_hand_open(
                left_hand.landmark
            )

            open_right = is_hand_open(
                right_hand.landmark
            )


            # -----------------------------------------------
            # WRISTS
            # -----------------------------------------------

            left_wrist = (
                left_hand.landmark[0]
            )

            right_wrist = (
                right_hand.landmark[0]
            )


            # -----------------------------------------------
            # RAW ANGLE
            # -----------------------------------------------

            raw_angle = (
                calculate_steering_angle(
                    left_wrist,
                    right_wrist
                )
            )


            # =================================================
            # CALIBRATION
            # =================================================

            if not calibrated:

                elapsed = (
                    time.time()
                    - calibration_start
                )


                calibration_samples.append(
                    raw_angle
                )


                if elapsed >= CALIBRATION_DURATION:

                    if calibration_samples:

                        calibration_angle = (
                            sum(
                                calibration_samples
                            )
                            / len(
                                calibration_samples
                            )
                        )


                    calibrated = True


                    print(
                        "Calibration complete."
                    )

                    print(
                        f"Zero angle: "
                        f"{calibration_angle:.2f}"
                    )


                target_angle = 0


            # =================================================
            # NORMAL STEERING
            # =================================================

            else:

                target_angle = (
                    raw_angle
                    - calibration_angle
                )


                # Dead zone
                if abs(
                    target_angle
                ) <= DEAD_ZONE:

                    target_angle = 0


                # Clamp
                target_angle = max(
                    -MAX_STEERING,
                    min(
                        MAX_STEERING,
                        target_angle
                    )
                )


            # =================================================
            # SMOOTHING
            # =================================================

            current_angle += (
                target_angle
                - current_angle
            ) * SMOOTHING_FACTOR


            steering_angle = current_angle


            # =================================================
            # KEYBOARD
            # =================================================

            update_keyboard(
                open_left,
                open_right,
                steering_angle
            )


            # =================================================
            # SPEED
            # =================================================

            both_closed = (
                not open_left
                and not open_right
            )

            both_open = (
                open_left
                and open_right
            )


            if both_closed:

                action = "ACCELERATE"

                speed += ACCELERATION


            elif both_open:

                action = "BRAKE"

                speed -= BRAKING


            elif (
                steering_angle
                < -DEAD_ZONE
            ):

                action = "LEFT"

                speed -= FRICTION


            elif (
                steering_angle
                > DEAD_ZONE
            ):

                action = "RIGHT"

                speed -= FRICTION


            else:

                action = "CRUISE"

                speed -= FRICTION


        # ====================================================
        # ONLY ONE HAND
        # ====================================================

        elif left_hand or right_hand:

            tracking_ok = False

            detection_warning = (
                "WARNING: SHOW BOTH HANDS"
            )

            release_all_keys()

            action = "PAUSED - ONE HAND"

            target_angle = 0

            current_angle += (
                target_angle
                - current_angle
            ) * SMOOTHING_FACTOR

            steering_angle = current_angle

            speed -= BRAKING


        # ====================================================
        # NO HANDS
        # ====================================================

        else:

            tracking_ok = False

            detection_warning = (
                "WARNING: HANDS NOT DETECTED"
            )

            release_all_keys()

            action = "NO HANDS"

            target_angle = 0

            current_angle += (
                target_angle
                - current_angle
            ) * SMOOTHING_FACTOR

            steering_angle = current_angle

            speed -= BRAKING


        # ====================================================
        # SPEED LIMIT
        # ====================================================

        speed = max(
            0,
            min(
                100,
                speed
            )
        )


        # ====================================================
        # TITLE
        # ====================================================

        cv2.putText(
            frame,
            "AI VIRTUAL STEERING WHEEL",
            (20, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (255, 255, 255),
            2
        )


        # ====================================================
        # FPS
        # ====================================================

        cv2.putText(
            frame,
            f"FPS: {fps:.1f}",
            (20, 65),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (0, 255, 255),
            2
        )


        # ====================================================
        # HAND STATUS
        # ====================================================

        if left_hand and right_hand:

            left_state = (
                "OPEN"
                if open_left
                else "CLOSED"
            )

            right_state = (
                "OPEN"
                if open_right
                else "CLOSED"
            )


            cv2.putText(
                frame,
                f"Left: {left_state}",
                (20, 95),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                2
            )


            cv2.putText(
                frame,
                f"Right: {right_state}",
                (20, 125),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                2
            )


        elif left_hand or right_hand:

            cv2.putText(
                frame,
                "ONLY ONE HAND DETECTED",
                (20, 95),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 255),
                2
            )


        else:

            cv2.putText(
                frame,
                "NO HANDS",
                (20, 95),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 0, 255),
                2
            )


        # ====================================================
        # CONFIDENCE
        # ====================================================

        confidence_percent = (
            average_confidence * 100
        )


        cv2.putText(
            frame,
            f"Confidence: "
            f"{confidence_percent:.1f}%",
            (20, 155),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2
        )


        # ====================================================
        # STEERING
        # ====================================================

        cv2.putText(
            frame,
            f"Steering: "
            f"{steering_angle:.1f} deg",
            (20, 185),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2
        )


        # ====================================================
        # CALIBRATION
        # ====================================================

        if not calibrated:

            elapsed = (
                time.time()
                - calibration_start
            )

            remaining = max(
                0,
                CALIBRATION_DURATION
                - elapsed
            )


            cv2.putText(
                frame,
                "CALIBRATING - HOLD HANDS FLAT",
                (20, 220),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (0, 255, 255),
                2
            )


            cv2.putText(
                frame,
                f"Time: {remaining:.1f}s",
                (20, 250),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                2
            )


        else:

            cv2.putText(
                frame,
                "CALIBRATED",
                (20, 220),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (0, 255, 0),
                2
            )


        # ====================================================
        # ACTION
        # ====================================================

        cv2.putText(
            frame,
            f"ACTION: {action}",
            (20, 285),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 255),
            2
        )


        # ====================================================
        # WARNING
        # ====================================================

        if detection_warning:

            cv2.putText(
                frame,
                detection_warning,
                (20, 325),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (0, 255, 255),
                2
            )


        # ====================================================
        # STATUS BAR
        # ====================================================

        draw_status_bar(
            frame,
            True,
            tracking_ok,
            True
        )


        # ====================================================
        # STEERING WHEEL
        # ====================================================

        draw_steering_wheel(
            frame,
            steering_angle
        )


        # ====================================================
        # SPEEDOMETER
        # ====================================================

        draw_speedometer(
            frame,
            speed
        )


        # ====================================================
        # DISPLAY
        # ====================================================

        cv2.imshow(
            "AI Virtual Steering Wheel",
            frame
        )


        # ====================================================
        # QUIT
        # ====================================================

        if cv2.waitKey(1) & 0xFF == ord("q"):

            break


# ============================================================
# SAFE SHUTDOWN
# ============================================================

finally:

    print(
        "Releasing controls..."
    )

    release_all_keys()

    cap.release()

    hands.close()

    cv2.destroyAllWindows()

    print(
        "AI Virtual Steering Wheel stopped."
    )