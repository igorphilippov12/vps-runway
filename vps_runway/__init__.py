"""Console entry point for the installed distribution."""
import sys


def main():
    if sys.argv[1:2] == ['alerts']:
        del sys.argv[1]
        from .alerts import main as run
    else:
        from .runway import main as run
    return run()
