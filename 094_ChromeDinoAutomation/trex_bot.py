"""
Chrome T-Rex Run Bot
====================
Automates playing the Chrome Dino / T-Rex Run game (https://elgoog.im/t-rex/)
by watching a small region of the screen in front of the dinosaur and pressing
the space bar when an obstacle enters the detection zone.

Usage:
    1. Install dependencies:
       pip install -r requirements.txt

    2. Calibrate the detection box (one-time setup):
       python trex_bot.py --calibrate

    3. Run the bot:
       python trex_bot.py

Move your mouse to the top-left corner of the screen at any time to trigger
PyAutoGUI's fail-safe and stop the script, or press Ctrl+C in the terminal.
"""

import argparse
import json
import time
from pathlib import Path

import pyautogui
from PIL import ImageGrab, ImageOps

CONFIG_PATH = Path(__file__).with_name("trex_config.json")

# PyAutoGUI safety: moving mouse to (0, 0) aborts the script.
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0  # Remove default 0.1s pause between calls for fast reaction.


def calibrate() -> dict:
    """Interactively record the obstacle detection box and sky sample point."""
    print("=== T-Rex Bot Calibration ===")
    print("Open https://elgoog.im/t-rex/ in your browser and start a game (press Space),")
    print("then pause or let it sit so you can see the dinosaur and ground.\n")

    input("1. Hover your mouse at the TOP-LEFT of the detection zone (just in front of the dino) and press Enter...")
    x1, y1 = pyautogui.position()
    print(f"   Recorded top-left: ({x1}, {y1})")

    input("2. Hover your mouse at the BOTTOM-RIGHT of the detection zone (above the ground line) and press Enter...")
    x2, y2 = pyautogui.position()
    print(f"   Recorded bottom-right: ({x2}, {y2})")

    left, right = min(x1, x2), max(x1, x2)
    top, bottom = min(y1, y2), max(y1, y2)

    config = {
        "bbox": [left, top, right, bottom],
        "color_threshold": 40,
        "jump_cooldown": 0.18,
    }
    CONFIG_PATH.write_text(json.dumps(config, indent=2))
    print(f"\nSaved configuration to {CONFIG_PATH}")
    return config


def load_config() -> dict:
    """Load saved calibration config, or run calibration if missing."""
    if not CONFIG_PATH.exists():
        print("No calibration file found. Starting calibration...")
        return calibrate()
    return json.loads(CONFIG_PATH.read_text())


def has_obstacle(bbox: tuple[int, int, int, int], threshold: int) -> bool:
    """
    Capture the detection box, convert to grayscale, and check if any pixel
    differs enough from the background (top-left corner pixel) to indicate an obstacle.
    Works in both day mode (light bg) and night mode (dark bg).
    """
    img = ImageGrab.grab(bbox=bbox)
    gray = ImageOps.grayscale(img)
    pixels = list(gray.getdata())

    bg_value = pixels[0]
    for px in pixels:
        if abs(px - bg_value) > threshold:
            return True
    return False


def run_bot(config: dict, start_delay: float = 3.0) -> None:
    """Main game loop."""
    bbox = tuple(config["bbox"])
    threshold = config.get("color_threshold", 40)
    cooldown = config.get("jump_cooldown", 0.18)

    print(f"Detection box: {bbox}")
    print(f"Switch to your browser window! Starting in {start_delay:.0f} seconds...")
    time.sleep(start_delay)

    # Press space once to start the game if it hasn't started yet.
    pyautogui.press("space")
    print("Bot is running. Move mouse to top-left corner or press Ctrl+C to stop.")

    last_jump = 0.0
    try:
        while True:
            now = time.monotonic()
            if now - last_jump >= cooldown and has_obstacle(bbox, threshold):
                pyautogui.press("space")
                last_jump = now
    except KeyboardInterrupt:
        print("\nBot stopped by user.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Automate the Chrome T-Rex Run game.")
    parser.add_argument(
        "--calibrate",
        action="store_true",
        help="Interactively set the screen detection box.",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=3.0,
        help="Seconds to wait before starting so you can focus the browser (default: 3.0).",
    )
    args = parser.parse_args()

    config = calibrate() if args.calibrate else load_config()
    run_bot(config, start_delay=args.delay)


if __name__ == "__main__":
    main()
