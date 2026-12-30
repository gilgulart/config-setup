"""Transição de instalações existentes para versões com tl update."""
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root / "src"))
from config_setup import updates, ui  # noqa: E402


def main():
    import subprocess
    try:
        if sys.argv[1:] == ["--recover"]:
            token = updates.request(None, "pending")["token"]
            if not token:
                print("Nenhuma operação pendente.")
                return 0
            print("Confira se nenhum atualizador ainda está em execução.")
            if input(f"Desfazer a operação local interrompida {token}? [s/N] ").lower() == "s":
                updates.request(None, "abort", token=token)
                print("Recuperação concluída.")
            return 0
        if sys.argv[1:]:
            raise ValueError("Uso: upgrade.py [--recover]")
        args = ["update", "--offline", "--dist", str(root / "dist"), "--save-source"]
        return updates.run(args, ui.Screen(ui.colors_enabled()), bootstrap=True)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print("Erro:", exc, file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
