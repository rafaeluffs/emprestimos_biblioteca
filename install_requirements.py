"""
Instala as dependências do projeto lendo o requirements.txt.
Uso:
    python install_requirements.py
"""

import os
import subprocess
import sys


def main() -> int:
    req_path = os.path.join(os.path.dirname(__file__), "requirements.txt")
    if not os.path.exists(req_path):
        print("requirements.txt não encontrado.")
        return 1

    print("Instalando dependências a partir de requirements.txt ...")
    try:
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "-r", req_path]
        )
    except subprocess.CalledProcessError as exc:
        print(f"Falha na instalação (código {exc.returncode}).")
        return exc.returncode

    print("Dependências instaladas com sucesso.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

