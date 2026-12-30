"""Interface de configuração e recuperação do ambiente."""

import argparse
import os
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path

from . import files, modules, player, providers, ui
from .inventory import scan, windows_mount
from .planner import plan
from .profile import load_profile
from .system import detect, wsl_command

try:
    import click
    import questionary
    import typer
except ModuleNotFoundError:
    questionary = typer = None

PROGRAM = "tothless"
VERSION = "0.6.0"
OPERATIONS = ("detect", "scan", "doctor", "plan", "install", "restore", "mascot")


def interactive():
    return sys.stdin.isatty() and sys.stdout.isatty()


class Cancelled(ValueError):
    pass


def animate(opts, scene):
    if ui.panel.get() or opts is None or opts.operation not in (None, "install", "restore"):
        return
    if not opts.yes and not opts.no_color and interactive():
        player.play(scene, pair=True, caption=("TOTHLESS", *ui.CAPTIONS[scene]))


def demo(opts):
    if opts.backup:
        raise ValueError(f"Uso: {PROGRAM} mascot")
    if opts.yes or not interactive() or not ui.colors_enabled(opts.no_color):
        print("Tothless - demonstração do mascote")
        return 0
    if player.play("demo", pair=True, caption=("TOTHLESS", *ui.CAPTIONS["demo"])) is False:
        print("Tothless - use um terminal com cores RGB, Unicode e pelo menos 33 × 13.")
    return 0


def parse(args):
    usage = " | ".join(OPERATIONS)
    if typer:
        app = typer.Typer(add_completion=False, pretty_exceptions_enable=False)

        @app.command()
        def options(
            operation: str | None = typer.Argument(None, help=usage),
            backup: str | None = typer.Argument(None),
            target: str | None = None,
            distro: str | None = None,
            profile: str = "default",
            local: str | None = None,
            module: list[str] = typer.Option(None, "--module"),
            yes: bool = typer.Option(False, "--yes"),
            elevate: bool = typer.Option(False, "--elevate"),
            rules: bool = typer.Option(False, "--rules"),
            skills: bool = typer.Option(False, "--skills"),
            abnt2: bool = typer.Option(False, "--abnt2"),
            no_color: bool = typer.Option(False, "--no-color"),
        ):
            return argparse.Namespace(**locals())

        try:
            return app(args=args, prog_name=PROGRAM, standalone_mode=False)
        except click.ClickException as error:
            error.show()
            return error.exit_code

    parser = argparse.ArgumentParser(prog=PROGRAM, allow_abbrev=False)
    parser.add_argument("operation", nargs="?", help=usage)
    parser.add_argument("backup", nargs="?")
    parser.add_argument("--target")
    parser.add_argument("--distro")
    parser.add_argument("--profile", default="default")
    parser.add_argument("--local")
    parser.add_argument("--module", action="append")
    for option in ("--yes", "--elevate", "--rules", "--skills", "--abnt2", "--no-color"):
        parser.add_argument(option, action="store_true")
    return parser.parse_args(args)


def ask():
    if not interactive() or not questionary:
        raise ValueError("Informe as opções explicitamente ou use um terminal com Questionary.")
    return questionary


def prompt_style(screen):
    if not screen.styled:
        return {"qmark": "  ?"}
    color = screen.green
    return {
        "qmark": "  ?",
        "style": ask().Style([
            ("qmark", f"bold {color}"), ("question", "bold"),
            ("answer", f"bold {color}"), ("pointer", f"bold {color}"),
            ("highlighted", "bold underline"), ("selected", color),
        ]),
    }


def confirm(message, screen):
    if ui.panel.get() or sys.stdin.isatty():
        if not ui.confirm(message):
            raise Cancelled("Operação cancelada.")
        return
    if not ask().confirm(message, default=False, **prompt_style(screen)).ask():
        raise Cancelled("Operação cancelada.")


def forward(options):
    if not options.distro:
        raise ValueError("Informe --distro com o nome da distribuição Ubuntu no WSL2.")
    script = (
        'export PATH="$HOME/.local/bin:$PATH"; '
        'if [ -f "$HOME/.nvm/nvm.sh" ]; then . "$HOME/.nvm/nvm.sh"; fi; '
        'exec "$HOME/.local/bin/tothless" "$@"'
    )
    command = wsl_command(options.distro, ["/bin/bash", "-c", script, PROGRAM])
    version = subprocess.run(
        [*command, "--version"], capture_output=True, text=True, timeout=30
    )
    if version.returncode or version.stdout.strip() != VERSION:
        raise ValueError(f"Instale tothless {VERSION} também na distribuição escolhida.")
    args = ["--target", "wsl", f"--profile={options.profile}"]
    if options.operation:
        args.append(options.operation)
    if options.backup:
        args.append(options.backup)
    if options.local:
        args.append(f"--local={options.local}")
    for module in options.module or []:
        args.append(f"--module={module}")
    for flag in ("yes", "elevate", "rules", "skills", "abnt2", "no_color"):
        if getattr(options, flag):
            args.append("--" + flag.replace("_", "-"))
    return subprocess.run([*command, *args]).returncode


@contextmanager
def local_path(target):
    if target.scenario != "wsl":
        yield
        return
    original = os.environ.get("PATH", "")
    try:
        os.environ["PATH"] = os.pathsep.join(
            path for path in original.split(os.pathsep)
            if path and os.path.isabs(path) and not windows_mount(path)
        )
        yield
    finally:
        os.environ["PATH"] = original


def execute(opts, show):
    target = detect()
    with local_path(target):
        return execute_local(opts, show, target)


def execute_local(opts, show, target):
    op = opts.operation
    if op and op not in OPERATIONS:
        raise ValueError("Comandos disponíveis: " + ", ".join(OPERATIONS) + ui.suggest(op, ui.COMMANDS))
    if (op == "restore") != bool(opts.backup):
        raise ValueError(f"Uso: {PROGRAM} restore BACKUP_ID")
    if not op and opts.yes:
        raise ValueError("Use install ou restore com --yes.")
    if not op and not interactive():
        raise ValueError(f"Informe um comando. Consulte {PROGRAM} --help.")
    if not op and questionary:
        animate(opts, "welcome")
    if target.scenario == "windows":
        if not opts.target and not op:
            opts.target = ask().select("Destino", choices=["windows", "wsl"], **prompt_style(show)).ask()
            if opts.target is None:
                raise Cancelled("Operação cancelada.")
            if opts.target == "wsl":
                opts.distro = opts.distro or ask().text("Distribuição Ubuntu", **prompt_style(show)).ask()
                if opts.distro is None:
                    raise Cancelled("Operação cancelada.")
        if not opts.target:
            raise ValueError("Informe --target windows ou --target wsl --distro NOME.")
        if opts.target == "wsl" and target.supported:
            return forward(opts)
    if opts.distro or (opts.target and opts.target != target.scenario):
        raise ValueError("Destino incompatível com este sistema.")
    if op and show.styled:
        show.heading(ui.TITLES[op], VERSION)
    destination = target.scenario
    if show.styled:
        destination = {"wsl": "Ubuntu · WSL2", "ubuntu": "Ubuntu", "windows": "Windows"}.get(
            target.scenario, target.scenario
        )
    show.field("Destino", f"{destination} ({target.arch})")
    if not target.supported:
        raise ValueError("Sistema ou arquitetura sem suporte.")
    if op == "detect":
        return 0
    home = Path.home()
    actions = []
    blocked = False
    elevation_tool = None
    names = []
    if op == "restore":
        pending = files.preview_restore(home, opts.backup)
        if show.styled:
            show.field("Recuperar", opts.backup)
        show("Restauração de arquivos. Os pacotes instalados serão mantidos.")
    else:
        available = scan(target.scenario)
        if not show.styled or op in ("scan", "doctor"):
            show.inventory(available)
        if op == "scan":
            return 0
        if opts.local:
            opts.local = Path(opts.local)
        if op == "doctor":
            manager = "winget" if target.scenario == "windows" else "apt-get"
            if manager not in available:
                raise ValueError(f"Pré-requisito ausente: {manager}")
            choices = load_profile(target.scenario, opts.profile, opts.local, opts.module or None)
            missing = plan(target, choices, available)
            if missing:
                raise ValueError("Pendências: " + ", ".join(a.command for a in missing))
            show.note("Ferramentas do perfil disponíveis.")
            return 0

        show.field("Perfil", opts.profile)
        selected = load_profile(target.scenario, opts.profile, opts.local, opts.module or None)
        if opts.skills and "git" not in selected:
            selected = load_profile(target.scenario, opts.profile, opts.local, ["git", *selected])
        if not op:
            if show.styled:
                print()
            chosen = ask().checkbox(
                "Quais módulos deseja configurar?", choices=selected,
                instruction="(Espaço para marcar, Enter para revisar)",
                **prompt_style(show),
            ).ask()
            if not chosen:
                raise Cancelled("Operação cancelada.")
            selected = load_profile(target.scenario, opts.profile, opts.local, ["git", *chosen] if opts.skills else chosen)
        if "herdr" in selected and not available.get("herdr-app"):
            reason = (
                "Herdr Desktop não encontrado no PATH. Instale o aplicativo em "
                "https://herdr.dev/app/ e reabra o terminal."
            )
            remaining = [name for name in selected if name != "herdr"]
            if not remaining or opts.abnt2 or op == "plan" or opts.yes or not interactive():
                raise ValueError(reason + " Para prosseguir sem ele, exclua herdr da seleção.")
            selected = load_profile(target.scenario, opts.profile, opts.local, remaining)
            if "herdr" in selected:
                raise ValueError(reason + " Outro módulo depende do Herdr.")
            show.field("Herdr", reason, code="1;38;2;"+ui.rgb(show.colors["warning"]))
            confirm("Continuar sem instalar ou configurar o Herdr?", show)
        show.field("Módulos" if show.styled else "Módulos e dependências", ", ".join(selected))
        actions = plan(target, selected, available)
        pending = modules.changes(home, target, selected, abnt2=opts.abnt2)
        if (opts.rules or opts.skills) and "codex" not in selected:
            raise ValueError("--rules e --skills exigem o módulo codex.")
        if opts.rules:
            pending.append(files.preview(home, ".codex/AGENTS.md",
                                         (modules.ASSETS / "codex/AGENTS.md").read_bytes()))
        if opts.skills:
            from . import extensions
            names = extensions.pending(home)
            for name in names:
                show.field("Instalar habilidades", name)
        seen = set()
        for action in actions:
            try:
                for cmd in providers.commands(target, action):
                    if cmd[0] in ("winget", "sudo"):
                        elevation_tool = cmd[0]
                    if tuple(cmd) not in seen:
                        show.field("Executar", " ".join(cmd), code=show.accent)
                        seen.add(tuple(cmd))
            except ValueError as error:
                blocked = True
                show.field(f"Bloqueado ({action.module})", str(error), code="1;38;2;"+ui.rgb(show.colors["warning"]))
        if opts.abnt2:
            pending.append(modules.check_abnt2(home))
            show("Compilar biblioteca ABNT2 para Herdr.")

    changed = sum(change.changed for change in pending)
    if changed:
        show.section(f"Arquivos afetados ({changed})")
    conflicts = []
    for change in pending:
        if change.changed:
            verb = "Remover" if change.content is None else "Gravar"
            if change.conflict:
                conflicts.append(change.path)
                verb += " (conflito)"
            show.field(verb, change.path, code="1;38;2;"+ui.rgb(show.colors["warning"]) if change.conflict else show.accent)
    if blocked:
        raise ValueError("Revise a seleção de módulos antes de instalar.")
    has_changes = bool(actions or names or opts.abnt2 or any(change.changed for change in pending))
    if not has_changes:
        show.note("Nenhuma alteração prevista.")
    if op == "plan":
        return 0
    if conflicts and (opts.yes or not interactive()):
        raise ValueError("Conflitos exigem autorização individual em terminal interativo.")
    if not opts.yes:
        if not interactive():
            raise ValueError("Informe --yes para aplicar as alterações.")
        confirm("Aplicar as alterações acima?", show)
    for path in conflicts:
        confirm(f"Substituir ou remover as alterações locais de {path}?", show)
    if elevation_tool and not opts.elevate and not opts.yes:
        confirm(f"Autorizar o uso de {elevation_tool} com possível elevação de privilégios?", show)
        opts.elevate = True
    if has_changes:
        animate(opts, "peek")
    if op == "restore":
        backup = files.restore(home, opts.backup, pending, approved=conflicts)
    else:
        if opts.abnt2:
            pending[-1] = modules.compile_abnt2(home, pending[-1])
        if actions:
            providers.install(target, actions, elevate=opts.elevate)
        if names:
            extensions.install(home, names)
        backup = files.apply(home, pending, approved=conflicts)
    if backup:
        show.field("Backup", backup)
    elif not show.styled or has_changes:
        show("Nenhum arquivo alterado.")
    if backup or actions or names:
        animate(opts, "success")
    return 0


def run(args, *, panel=False):
    if args == ["--version"]:
        print(VERSION)
        return 0
    opts = None
    direct = [arg for arg in args if arg != "--no-color"]
    if any(flag in args for flag in ("--help", "-h")) and direct:
        name = "theme" if direct[0] == "appearance" else direct[0]
        ui.Screen(ui.colors_enabled("--no-color" in args)).help(VERSION, name)
        return 0
    if direct[:1] in (["update"], ["changelog"]):
        from . import updates
        try:
            return updates.run(direct, ui.Screen(ui.colors_enabled("--no-color" in args)))
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
            print("Erro:", error, file=sys.stderr)
            return 1
        except (KeyboardInterrupt, EOFError):
            return 130
    if direct[:1] == ["appearance"]:
        direct[0] = "theme"
    try:
        if (not direct and interactive()) or (direct and direct[0] in {"theme", "projects", "open", "startup", "prompt"}):
            from . import appearance, dashboard, projects
            disabled = "--no-color" in args
            screen = ui.Screen(ui.colors_enabled(disabled))
            target = detect()
            if not direct:
                def dispatch(command):
                    if command[0] in ("doctor", "install", "plan") and target.scenario == "windows":
                        command += ["--target", "windows"]
                    return run(command + (["--no-color"] if disabled or panel or ui.panel.get() else []), panel=True)
                return dashboard.run(screen, dispatch)
            with local_path(target):
                if direct[0] == "theme":
                    return appearance.run(direct[1:], screen, panel=panel)
                if direct[0] in ("startup", "prompt"):
                    from . import terminal
                    return terminal.run(direct, screen, target)
                return projects.run(direct, screen)
        if direct[:1] == ["setup"]:
            args = direct[1:] + (["--no-color"] if "--no-color" in args else [])
        try:
            opts = parse(args)
        except SystemExit as exc:
            return exc.code
        if isinstance(opts, int):
            return opts
        if opts.operation == "mascot":
            return demo(opts)
        screen = ui.Screen(ui.colors_enabled(opts.no_color or opts.yes))
        return execute(opts, screen)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        animate(opts, "sleep" if isinstance(error, Cancelled) else "surprise")
        label = "Erro"
        if opts and not opts.yes and sys.stderr.isatty() and ui.colors_enabled(opts.no_color):
            label = "Cancelado" if isinstance(error, Cancelled) else "Erro"
            label = ui.Screen(True).ink(label, "error")
        print(f"{label}:", error, *getattr(error, "__notes__", []), file=sys.stderr)
        return 1
    except (EOFError, KeyboardInterrupt):
        animate(opts, "sleep")
        return 130


def main():
    raise SystemExit(run(sys.argv[1:]))
