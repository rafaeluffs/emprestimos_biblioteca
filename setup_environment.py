"""
Instala todas as dependências listadas em requirements.txt.

Uso:
    python setup_environment.py

O script chama `python -m pip install -r requirements.txt`.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def main() -> int:
    req = Path("requirements.txt")
    if not req.exists():
        print("Arquivo requirements.txt não encontrado. Certifique-se de estar no diretório do projeto.")
        return 1

    cmd = [sys.executable, "-m", "pip", "install", "-r", str(req)]
    print("Instalando dependências com:", " ".join(cmd))
    try:
        result = subprocess.run(cmd, check=False)
        if result.returncode == 0:
            print("Dependências instaladas com sucesso.")
        else:
            print(f"pip retornou código {result.returncode}. Verifique o log acima.")
        return result.returncode
    except Exception as exc:
        print(f"Falha ao executar pip: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

