"""Build the portable CLI from an explicit allowlist. No local configs or credentials."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
FILES = ('runway.py', 'alerts.py', 'template.html', 'demo.json', 'LICENSE')
ENTRY = b"""import sys
if sys.argv[1:2] == ['alerts']:
    del sys.argv[1]
    from alerts import main
else:
    from runway import main
sys.exit(main())
"""


def build(destination):
    with ZipFile(destination, 'w') as archive:
        for name in (*FILES, '__main__.py'):
            info = ZipInfo(name, date_time=(2027, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o644 << 16
            data = ENTRY if name == '__main__.py' else (ROOT / name).read_bytes()
            archive.writestr(info, data.replace(b'\r\n', b'\n'), compress_type=ZIP_DEFLATED)


if __name__ == '__main__':
    build(ROOT / 'vps-runway.pyz')
