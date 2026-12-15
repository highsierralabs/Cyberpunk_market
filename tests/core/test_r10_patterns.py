"""The `rebuild-from-source` check's network pattern: it finds a network module imported or
named for import, and leaves alone a quoted word that only happens to be a module's name
(a material or a socket called "socket"). Added by the orchestrator under T00, 2026-12-14,
after a material named "socket" in src/cpm/alley failed every per-task check."""
import os
import sys

_CHECKS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "checks")
if _CHECKS not in sys.path:
    sys.path.insert(0, _CHECKS)

import checks_r10  # noqa: E402


def _hits(line):
    return bool(checks_r10.NETWORK.search(line))


def test_network_pattern_finds_network_use():
    for line in ("import socket", "import os, socket", "from urllib import request",
                 "x = __import__(\"socket\")", "importlib.import_module('requests')",
                 "s = socket.create_connection(addr)", "requests.get(url)",
                 "u = 'https://example.org/x'"):
        assert _hits(line), line


def test_network_pattern_ignores_names_that_are_only_words():
    for line in ("holder = mats.flat(ctx, \"socket\", \"#16171a\")",
                 "s = materials.emission_socket(mat)", "kinds = ('socket', 'plug')",
                 "ln.to_socket.name"):
        assert not _hits(line), line
