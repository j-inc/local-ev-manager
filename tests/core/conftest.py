"""Make the Home Assistant–free ``core`` package importable on its own.

These tests need only pytest: they import ``core`` directly, without loading
the integration (and so without Home Assistant).
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parents[2] / "custom_components" / "local_evse_charge_manager"))
