"""Smoke-test a prebuilt wheel in a fresh virtual environment without network access."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import venv
from zipfile import ZipFile


def check(wheel):
    with ZipFile(wheel) as archive:
        assert archive.testzip() is None
        files = {p for p in archive.namelist() if '.dist-info/' not in p}
        assert files == {'vps_runway/' + p for p in (
            '__init__.py', 'runway.py', 'alerts.py', 'demo.json', 'template.html'
        )}, files
    with tempfile.TemporaryDirectory() as tmp:
        cwd = Path(tmp)
        venv.create(cwd / 'env', with_pip=True)
        bin_dir = cwd / 'env' / ('Scripts' if os.name == 'nt' else 'bin')
        exe = '.exe' if os.name == 'nt' else ''
        env = os.environ.copy()
        env.pop('PYTHONPATH', None)
        env.pop('PYTHONHOME', None)

        def run(name, *args, expected=0):
            result = subprocess.run([bin_dir / (name + exe), *args], cwd=cwd,
                                    capture_output=True, env=env, timeout=60)
            assert result.returncode == expected, result.stderr
            return result.stdout

        run('python', '-m', 'pip', 'install', '--no-index', '--no-deps', wheel)
        run('vps-runway')
        assert 'Northstar' in (cwd / 'report.html').read_text('utf8')
        config = cwd / 'fixture.json'
        config.write_text('{"accounts":[{"name":"Cloud","currency":"EUR","balance":1,"daily":1}]}')
        result = run('vps-runway', config, '--json', '--check', '48', expected=2)
        assert json.loads(result)['accounts'][0]['stop'] == 86400
        assert b'funding risk' in run('vps-runway', 'alerts', config)


if __name__ == '__main__':
    check(Path(sys.argv[1]).resolve())
    print('Wheel passed offline installation, demo, forecast and alert checks.')
