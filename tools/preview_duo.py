"""Ensaio isolado. Use PYTHONPATH=src python3 tools/preview_duo.py."""

import argparse
import os
import shutil
import sys
import time

from config_setup import poses, stage, themes, welcome


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cycles", type=int, default=1, choices=range(1, 11))
    parser.add_argument("--short", action="store_true")
    args = parser.parse_args()
    if not (sys.stdin.isatty() and sys.stdout.isatty()) or "NO_COLOR" in os.environ:
        return
    cell = stage.cell_size()
    duration = 2000 if args.short else 5000
    with welcome.interruptible() as wait:
        try:
            print("\033[?1049h\033[?25l", end="")
            for key in themes.catalog():
                theme = themes.palette(key)
                size = None
                start = time.monotonic()
                while True:
                    elapsed = int((time.monotonic() - start) * 1000)
                    if elapsed >= duration * args.cycles:
                        break
                    current = shutil.get_terminal_size()
                    if size != current:
                        size = current
                        if size.columns < 40 or size.lines < 15:
                            return
                        canvas = stage.Stage(33, min(16, size.lines - 3), 2, 3, cell)
                        method = "Sixel" if canvas.scale else "Unicode"
                        print(f"\033[H\033[2J{theme['name']} · {method}", end="")
                    image = poses.frame("companions", elapsed % duration, short=args.short)
                    output = canvas.paint(image, theme)
                    if output:
                        print(output, end="", flush=True)
                    if os.getenv("TOTHLESS_MOTION") == "off" or wait(0.025):
                        return
        finally:
            print("\033[0m\033[?25h\033[?1049l", end="", flush=True)


if __name__ == "__main__":
    main()
