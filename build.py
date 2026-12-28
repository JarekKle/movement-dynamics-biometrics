import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APP_NAME = "MovementBiometrics"
DIST = ROOT / "dist" / APP_NAME


def main() -> None:
    args = set(sys.argv[1:])
    subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", f"{APP_NAME}.spec"],
                   cwd=ROOT, check=True)

    recordings_dir = "recordings"
    config_file = ROOT / "config.json"
    if config_file.exists():
        try:
            recordings_dir = json.loads(config_file.read_text(encoding="utf-8")) \
                .get("recording_config", {}).get("directory", recordings_dir)
        except (OSError, json.JSONDecodeError):
            pass

    if "--with-config" in args and config_file.exists():
        if Path(recordings_dir).is_absolute():
            print(f"WARNING: config.json uses an absolute recordings directory ({recordings_dir}); "
                  "it will not exist on another computer. Use a relative path, e.g. 'recordings'.")
        shutil.copy2(config_file, DIST / "config.json")
        print("Copied config.json")

    if "--no-recordings" not in args:
        source = Path(recordings_dir) if Path(recordings_dir).is_absolute() else ROOT / recordings_dir
        if source.is_dir():
            target = DIST / "recordings"
            shutil.copytree(source, target, dirs_exist_ok=True,
                            ignore=shutil.ignore_patterns("*.tmp"))
            print(f"Copied recordings: {source} -> {target}")
        else:
            print(f"No recordings directory at {source}; nothing copied.")

    print(f"\nDone: {DIST / (APP_NAME + '.exe')}")


if __name__ == "__main__":
    main()
