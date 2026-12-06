"""Detect local Gunpla diorama toolchain executables and write <WORKSPACE>/config/tools.json.

Workspace path defaults to $GUNPLA_WORKSPACE or ~/GunplaDiorama.
Optional cold archive defaults to $GUNPLA_COLD_ARCHIVE (empty if unset).
"""

import json
import os
import shutil
from pathlib import Path

WORKSPACE_ROOT = Path(os.environ.get("GUNPLA_WORKSPACE", str(Path.home() / "GunplaDiorama"))).expanduser()
COLD_ARCHIVE_ENV = os.environ.get("GUNPLA_COLD_ARCHIVE", "")
COLD_ARCHIVE_ROOT = Path(COLD_ARCHIVE_ENV).expanduser() if COLD_ARCHIVE_ENV else None
HOT_LIBRARY_ROOT = WORKSPACE_ROOT / "_library"
CONFIG_PATH = WORKSPACE_ROOT / "config" / "tools.json"


def find_exe(names, extra_globs=()):
    for name in names:
        hit = shutil.which(name)
        if hit:
            return str(Path(hit).resolve())
    for pattern in extra_globs:
        p = Path(pattern).expanduser()
        anchor = p.anchor
        if anchor:
            rel = str(p)[len(anchor):]
            matches = sorted(Path(anchor).glob(rel), reverse=True)
        else:
            matches = sorted(Path(".").glob(str(p)), reverse=True)
        for m in matches:
            if m.is_file():
                return str(m.resolve())
    return None


def detect_all():
    user_home = Path.home()
    local_app = Path(os.environ.get("LOCALAPPDATA", str(user_home / "AppData" / "Local")))
    cargo_bin = user_home / ".cargo" / "bin"
    uv_bin = user_home / ".local" / "bin"

    venv_win = WORKSPACE_ROOT / ".venv" / "Scripts" / "python.exe"
    venv_posix = WORKSPACE_ROOT / ".venv" / "bin" / "python"
    venv_python = str(venv_win) if venv_win.is_file() else (str(venv_posix) if venv_posix.is_file() else None)

    tools = {
        "forma": find_exe(["forma", "forma.exe"], [str(cargo_bin / "forma.exe"), str(cargo_bin / "forma")]),
        "forma_mcp": find_exe(["forma-mcp", "forma-mcp.exe"], [str(cargo_bin / "forma-mcp.exe"), str(cargo_bin / "forma-mcp")]),
        "forma_print": find_exe(["forma-print", "forma-print.exe"], [str(cargo_bin / "forma-print.exe"), str(cargo_bin / "forma-print")]),
        "uv": find_exe(["uv", "uv.exe"], [str(uv_bin / "uv.exe"), str(uv_bin / "uv")]),
        "venv_python": venv_python,
        "blender": find_exe(
            ["blender", "blender.exe"],
            [
                r"C:\Program Files\Blender Foundation\Blender*\blender.exe",
                r"D:\Program Files\Blender Foundation\Blender*\blender.exe",
                str(local_app / "Programs" / "Blender Foundation" / "Blender*" / "blender.exe"),
                "/Applications/Blender.app/Contents/MacOS/Blender",
            ],
        ),
        "f3d": find_exe(
            ["f3d", "f3d.exe"],
            [
                r"C:\Program Files\F3D\bin\f3d.exe",
                r"C:\Program Files\F3D\f3d.exe",
                str(local_app / "Programs" / "F3D" / "**" / "f3d.exe"),
                str(WORKSPACE_ROOT / "tools" / "f3d" / "**" / "f3d*"),
            ],
        ),
        "uvtools": find_exe(
            ["UVtoolsCmd", "UVtoolsCmd.exe", "UVtools", "UVtools.exe"],
            [
                r"C:\Program Files\UVtools\UVtoolsCmd.exe",
                r"C:\Program Files\UVtools\UVtools.exe",
                str(local_app / "Programs" / "UVtools" / "UVtoolsCmd.exe"),
                str(local_app / "Programs" / "UVtools" / "UVtools.exe"),
                str(WORKSPACE_ROOT / "tools" / "uvtools" / "**" / "UVtools*"),
            ],
        ),
        "sevenzip": find_exe(
            ["7z", "7z.exe", "7zz"],
            [
                r"C:\Program Files\7-Zip\7z.exe",
                r"C:\Program Files (x86)\7-Zip\7z.exe",
            ],
        ),
    }

    payload = {
        "schema_version": "1.0",
        "workspace_root": str(WORKSPACE_ROOT),
        "cold_archive_root": str(COLD_ARCHIVE_ROOT) if COLD_ARCHIVE_ROOT else "",
        "hot_library_root": str(HOT_LIBRARY_ROOT),
        "tools": tools,
        "printer_presets": {
            "fdm": {
                "compact_180": {"forma_print_id": "bambu_a1_mini", "volume_mm": [180, 180, 180]},
                "standard_220": {"forma_print_id": "creality_k1c", "volume_mm": [220, 220, 250]},
                "large_256": {"forma_print_id": "bambu_p1s", "volume_mm": [256, 256, 256]},
            },
            "sla": {
                "resin_7in": {"forma_print_id": "elegoo_mars_5_ultra", "volume_mm": [153, 77, 165]},
                "resin_10in": {"forma_print_id": "elegoo_saturn_4_ultra", "volume_mm": [218, 122, 220]},
            },
        },
        "default_tolerances": {
            "fdm_pin_clearance_mm": 0.25,
            "sla_pin_clearance_mm": 0.12,
        },
        "default_materials": {
            "fdm": "PLA",
            "sla": "RESIN_TOUGH",
        },
    }

    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return payload


if __name__ == "__main__":
    data = detect_all()
    print(json.dumps(data, indent=2, ensure_ascii=False))
