from config_setup import cli, themes, ui


def test_layout():
    assert ui.layout(105, 24) == "wide"
    assert ui.layout(105, 23) == ui.layout(60, 20) == "compact"
    assert ui.layout(59, 24) == "small"


def test_cards():
    for name in themes.catalog():
        screen = ui.Screen(True, theme=themes.palette(name))
        for row in screen.card("Projetos", ["ação", "界" * 30], 23):
            assert ui.width(row) == 23


def test_subhelp(capsys):
    for name in ["theme", "projects", "startup", "prompt", "update"]:
        assert cli.run([name, "--help", "--no-color"]) == 0
        output = capsys.readouterr().out
        assert "tl " + name in output and "usage:" not in output and "\033" not in output


def test_duo():
    from config_setup import duo

    for key in themes.catalog():
        for scene in duo.SCENES:
            art = duo.render(themes.palette(key), scene, 0.4)
            assert len(art) == 13
            assert all(ui.width(row) == 33 for row in art)


def test_compact(monkeypatch, capsys):
    import sys

    from config_setup import welcome

    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(sys.stdout, "isatty", lambda: True)
    monkeypatch.delenv("CI", raising=False)
    welcome.show("compact", color=False)
    text = capsys.readouterr().out
    assert len(text.splitlines()) == 3 and "\033" not in text


def test_cleanup_on_error(monkeypatch, capsys):
    import pytest

    from config_setup import dashboard

    monkeypatch.setattr(dashboard.player, "_enable_vt", lambda stack: True)

    def fail(self):
        raise RuntimeError

    monkeypatch.setattr(dashboard.Panel, "loop", fail)
    with pytest.raises(RuntimeError):
        dashboard.run(ui.Screen(True), None)
    assert capsys.readouterr().out.endswith("\033[?25h\033[?1049l")


def test_real_terminal(tmp_path):
    import os
    import subprocess
    import sys
    import time

    import pytest

    if os.name == "nt":
        pytest.skip("PTY POSIX")
    import pty
    import select
    import termios

    for columns, rows, plain in [
        (120, 30, False),
        (80, 24, False),
        (60, 20, False),
        (105, 23, True),
    ]:
        master, slave = pty.openpty()
        termios.tcsetwinsize(slave, (rows, columns))
        original = termios.tcgetattr(slave)
        env = dict(
            os.environ, HOME=str(tmp_path), TERM="xterm", PYTHONPATH="src", TOTHLESS_MOTION="off"
        )
        env.pop("NO_COLOR", None)
        if plain:
            env["NO_COLOR"] = "1"
        proc = subprocess.Popen(
            [sys.executable, "-m", "config_setup"], stdin=slave, stdout=slave, stderr=slave, env=env
        )

        def until(label, master=master):
            data = b""
            end = time.monotonic() + 4
            while label.encode() not in data and time.monotonic() < end:
                if select.select([master], [], [], 0.1)[0]:
                    data += os.read(master, 65536)
            assert label.encode() in data, data[-600:]
            return data

        try:
            first = until("Cadastrar")
            assert (b"\033[?1049h" in first) != plain
            for keys, label in [
                (b"\033[B\033OA\033[1;5C2", "Paleta"),
                (b"3", "herdr"),
                (b"4", "compact"),
                (b"5", "Consultar"),
                (b"\033", "Cadastrar"),
                ("/ação".encode(), "ação"),
                (b"\033", "Cadastrar"),
            ]:
                os.write(master, keys)
                data = until(label)
                if plain:
                    assert b"\033" not in data
            os.write(master, b"q")
            if not plain:
                until("\033[?25h\033[?1049l")
            assert proc.wait(timeout=3) == 0
            assert original == termios.tcgetattr(slave)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            os.close(master)
            os.close(slave)


def test_inline_review_cancel(tmp_path, monkeypatch, capsys):
    import sys
    from pathlib import Path

    from config_setup import dashboard, system

    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.setattr(cli, "detect", lambda: system.System("ubuntu", "x86_64"))
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(sys.stdout, "isatty", lambda: True)
    keys = iter(["4", "down", "enter", "esc", "esc", "q"])
    monkeypatch.setattr(dashboard, "read_key", lambda *args: next(keys))
    monkeypatch.setattr("builtins.input", lambda *args: (_ for _ in ()).throw(AssertionError()))
    assert cli.run(["--no-color"]) == 0
    output = capsys.readouterr().out
    assert "Revisão" in output and ".bashrc" in output and "Operação cancelada" in output
    assert "\033" not in output and not (tmp_path / ".bashrc").exists()


def test_static_until_operation(monkeypatch, capsys):
    import os

    from config_setup import dashboard

    monkeypatch.setattr("shutil.get_terminal_size", lambda: os.terminal_size((120, 30)))
    monkeypatch.setenv("WT_SESSION", "test")
    monkeypatch.delenv("TOTHLESS_MOTION", raising=False)
    panel = dashboard.Panel(ui.Screen(True), None)
    panel.draw()
    initial = capsys.readouterr().out
    assert "Projetos" in initial and "\033P" not in initial
    panel.draw()
    assert not capsys.readouterr().out
    now = [100.0]
    monkeypatch.setattr(dashboard.time, "monotonic", lambda: now[0])
    panel.draw()
    assert not capsys.readouterr().out
    panel.react("groom")
    now[0] += 0.8
    panel.draw()
    diff = capsys.readouterr().out
    assert diff and "\033[2J" not in diff and "Projetos" not in diff
    assert "Estado" not in diff and "\n" not in diff
    now[0] += 2
    panel.draw()
    assert capsys.readouterr().out
    assert panel.reaction is None
    panel.draw()
    assert not capsys.readouterr().out
    monkeypatch.setenv("TOTHLESS_MOTION", "off")
    panel.react("groom")
    assert panel.reaction is None


def test_operation_reaction(monkeypatch):
    import os

    from config_setup import dashboard

    monkeypatch.setattr("shutil.get_terminal_size", lambda: os.terminal_size((120, 30)))
    monkeypatch.delenv("TOTHLESS_MOTION", raising=False)
    panel = dashboard.Panel(ui.Screen(True), lambda args: 0)
    panel.perform(["doctor"])
    assert panel.reaction is None
    panel.perform(["install"])
    assert panel.reaction[0] == "groom"
    monkeypatch.setattr(dashboard, "read_key", lambda timeout: "q")
    assert panel.loop() == 0
    assert panel.reaction is None
