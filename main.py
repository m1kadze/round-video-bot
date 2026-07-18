import sys
from pathlib import Path


def main() -> None:
    sys.path.insert(0, str(Path(__file__).parent / "src"))
    from round_video_bot.main import main as run

    run()


if __name__ == "__main__":
    main()
