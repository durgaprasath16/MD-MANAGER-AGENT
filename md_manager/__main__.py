"""Allow executing `python3 -m md_manager`."""

from md_manager.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
