"""Isolated entry point used by the Nix wrapper."""

import os
import sys
from pathlib import Path

if __name__ == "__main__":
    if os.geteuid() == 0:
        sys.exit(
            "Run framework-settings as your normal user. Only system operations use sudo."
        )
    sys.path.insert(0, str(Path(__file__).parent))
    from framework_settings.cli import main

    main()
