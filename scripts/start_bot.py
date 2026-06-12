import os
import sys


def main() -> None:
    os.execvp(sys.executable, [sys.executable, "-m", "bot.main"])


if __name__ == "__main__":
    main()
