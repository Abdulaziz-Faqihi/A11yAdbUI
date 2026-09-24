"""Entry point for running A11yAdbUI as a module or script."""

import sys

from a11yadbui.bootstrap import bootstrap


def main() -> None:
    """Run the application entry point."""
    sys.exit(bootstrap())


if __name__ == "__main__":
    main()
