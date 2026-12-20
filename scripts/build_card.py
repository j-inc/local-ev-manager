#!/usr/bin/env python3
"""Build the dashboard card the integration serves.

    python3 scripts/build_card.py              # card/ → custom_components/…/frontend/
    python3 scripts/build_card.py --check      # fail if the built file is out of date
    python3 scripts/build_card.py --add mdiCarBattery mdiFlash
                                               # fetch more icons from @mdi/js into card/icons.json

The card is plain JavaScript with no runtime dependencies. The only build step
is inlining the Material Design Icons paths it uses (card/icons.json), so the
served file is self-contained.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "card" / "evse-charge-card.js"
ICONS = ROOT / "card" / "icons.json"
OUT = ROOT / "custom_components" / "local_evse_charge_manager" / "frontend" / "evse-charge-card.js"
MDI_URL = "https://cdn.jsdelivr.net/npm/@mdi/js@7.4.47/mdi.js"
BANNER = (
    "/* EVSE Charge Card — built file, edit card/evse-charge-card.js and run scripts/build_card.py. "
    "Icons: Material Design Icons (Apache-2.0). */\n"
)


def build() -> str:
    src = SRC.read_text()
    icons = json.loads(ICONS.read_text())
    used = set(re.findall(r"icon\('([A-Za-z0-9]+)'\)", src)) | set(re.findall(r"icon: '([A-Za-z0-9]+)'", src))
    used |= set(re.findall(r"'([a-z][A-Za-z0-9]+)'", src[src.index("SOURCE_ICON"):src.index("\n", src.index("SOURCE_ICON"))]))
    missing = sorted(n for n in used if n not in icons)
    if missing:
        sys.exit(f"Icons used but not in card/icons.json: {', '.join(missing)} (add with --add mdi<Name>)")
    if "__ICONS__" not in src:
        sys.exit("card/evse-charge-card.js is missing the __ICONS__ placeholder")
    return BANNER + src.replace("__ICONS__", json.dumps(icons, separators=(",", ":")), 1)


def add_icons(names: list[str]) -> None:
    with urllib.request.urlopen(MDI_URL, timeout=60) as resp:  # noqa: S310 - fixed https URL
        mdi = resp.read().decode()
    icons = json.loads(ICONS.read_text())
    for name in names:
        m = re.search(rf'export var {re.escape(name)} = "([^"]+)"', mdi)
        if not m:
            sys.exit(f"Unknown icon: {name}")
        icons[name[3].lower() + name[4:]] = m.group(1)
    ICONS.write_text(json.dumps(icons, indent=1, sort_keys=True) + "\n")
    print(f"card/icons.json now has {len(icons)} icons")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true", help="fail if the built file is out of date")
    p.add_argument("--add", nargs="+", metavar="mdiName", help="fetch icons into card/icons.json")
    args = p.parse_args()
    if args.add:
        add_icons(args.add)
    out = build()
    if args.check:
        if not OUT.exists() or OUT.read_text() != out:
            sys.exit(f"{OUT.relative_to(ROOT)} is out of date: run python3 scripts/build_card.py")
        print("Card is up to date")
        return
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(out)
    print(f"{OUT.relative_to(ROOT)} written ({len(out) / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
