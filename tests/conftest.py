"""Configuração compartilhada dos testes.

Localmente, testes de integração são *pulados* quando o banco não está disponível.
No CI (EXIGIR_INTEGRACAO=1), um teste de integração pulado vira falha: assim o CI
nunca fica verde sem ter testado o banco e o dashboard de verdade.
"""

import os

import pytest

_integracao_pulados: list[str] = []


def pytest_runtest_logreport(report: pytest.TestReport) -> None:
    if report.skipped and "integracao" in report.keywords:
        _integracao_pulados.append(report.nodeid)


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    if os.environ.get("EXIGIR_INTEGRACAO") == "1" and _integracao_pulados:
        print("\nTestes de integração pulados (proibido com EXIGIR_INTEGRACAO=1):")
        for nodeid in _integracao_pulados:
            print(f"  - {nodeid}")
        session.exitstatus = pytest.ExitCode.TESTS_FAILED
