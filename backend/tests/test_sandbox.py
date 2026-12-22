"""Проверка настоящей песочницы. Пропускается, если нет Docker или образа sandbox-python."""

import asyncio
import shutil
import subprocess

import pytest

from app.core.config import settings
from app.services import code_executor as sandbox

pytestmark = [
    pytest.mark.real_sandbox,
    pytest.mark.skipif(
        not shutil.which("docker")
        or subprocess.run(["docker", "image", "inspect", settings.SANDBOX_IMAGE], capture_output=True).returncode != 0,
        reason="нет образа песочницы",
    ),
]


def run(code):
    return asyncio.run(sandbox.run_python(code))


def test_output():
    result = run("print('привет')")
    assert result.success and result.output.strip() == "привет"


def test_error():
    result = run("print(1)\nprint(x)")
    assert not result.success and "NameError" in result.error and result.output.strip() == "1"


def test_infinite_loop_leaves_no_container(monkeypatch):
    monkeypatch.setattr(settings, "SANDBOX_TIMEOUT", 1)
    assert "лимит" in run("while True: pass").error
    names = subprocess.run(["docker", "ps", "--format", "{{.Names}}"], capture_output=True, text=True).stdout
    assert "arena-" not in names


def test_output_flood_is_cut():
    result = run("while True: print('x' * 1000)")
    assert not result.success and len(result.output) <= sandbox.MAX_OUTPUT


def test_no_network():
    assert not run("import socket; socket.create_connection(('1.1.1.1', 80), 2)").success


def test_missing_image_is_not_players_fault(monkeypatch):
    monkeypatch.setattr(settings, "SANDBOX_IMAGE", "arena-no-such-image:none")
    with pytest.raises(sandbox.SandboxUnavailable):
        run("print(1)")
