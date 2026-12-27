"""Dùng cùng môi trường với main.py để gọi pyuic5 và pyrcc5."""

import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
DESIGN = ROOT / "ui"
OUTPUT = DESIGN / "generated"
FORMS = ("MainWindow", "Calendar", "Hours")


def build():
    OUTPUT.mkdir(exist_ok=True)
    (OUTPUT / "__init__.py").touch()
    # Chỉ thay các tệp cũ sau khi cả bốn lệnh biên dịch đều thành công.
    with TemporaryDirectory(prefix="qt-build-", dir=OUTPUT) as tmp:
        staging = Path(tmp)
        tasks = [("PyQt5.pyrcc_main", "resources.qrc", "resources_rc.py")]
        for form in FORMS:
            filename = form + ".ui"
            tree = ET.parse(DESIGN / filename)
            if tree.findtext("class") != form:
                raise ValueError(f"{filename} cần giữ tên lớp {form}.")
            tasks.append(("PyQt5.uic.pyuic", filename, f"ui_{form}.py"))

        for module, filename, target in tasks:
            path = staging / target
            command = [sys.executable, "-m", module]
            if module == "PyQt5.uic.pyuic":
                command.append("--from-imports")
            print(f"{filename} -> ui/generated/{target}", flush=True)
            subprocess.run([*command, filename, "-o", str(path)], cwd=DESIGN, check=True)
            if not path.is_file() or not path.stat().st_size:
                raise RuntimeError(f"Không tạo được {target}")
            compile(path.read_bytes(), target, "exec")
        for _, _, target in tasks:
            (staging / target).replace(OUTPUT / target)
    print("OK - Da bien dich 3 bieu mau va tai nguyen.")


if __name__ == "__main__":
    try:
        build()
    except (
        OSError,
        ValueError,
        subprocess.CalledProcessError,
        ET.ParseError,
        SyntaxError,
    ) as exc:
        print(f"Không thể biên dịch giao diện. {exc}", file=sys.stderr)
        raise SystemExit(1)
