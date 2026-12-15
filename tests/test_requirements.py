"""O requirements.txt do Streamlit Cloud precisa ter as mesmas versões do uv.lock.

Sem este teste, uma atualização feita com `uv add` mudaria o ambiente local
e o dashboard publicado continuaria em outra versão, sem ninguém perceber.
"""

import re
import tomllib
from pathlib import Path

RAIZ = Path(__file__).parent.parent


def versoes_do_lock() -> dict[str, str]:
    lock = tomllib.loads((RAIZ / "uv.lock").read_text(encoding="utf-8"))
    return {pacote["name"]: pacote["version"] for pacote in lock["package"]}


def versoes_do_requirements() -> dict[str, str]:
    versoes = {}
    for linha in (RAIZ / "dashboard" / "requirements.txt").read_text(encoding="utf-8").splitlines():
        linha = linha.split("#")[0].strip()
        if linha:
            nome, versao = linha.split("==")
            versoes[re.sub(r"\[.*\]", "", nome).lower()] = versao
    return versoes


def test_requirements_do_dashboard_seguem_o_uv_lock():
    lock = versoes_do_lock()
    for nome, versao in versoes_do_requirements().items():
        no_lock = lock.get(nome)
        assert no_lock == versao, f"{nome}: requirements.txt={versao}, uv.lock={no_lock}"
