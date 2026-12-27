"""Permite execução via `python -m accounting_agent`.
Quando uma pasta de pacote tem um arquivo chamado __main__.py,
o Python permite executá-la como módulo (python -m accounting_agent).
"""

from __future__ import annotations

import sys

# importa o main do módulo accounting_agent.cli
from accounting_agent.cli import main

# Se o arquivo for executado diretamente, executa o main do accounting_agent.cli
if __name__ == "__main__":
    # sys.exit() recebe um código de retorno e passa para o Sistema Operacional
    # Por convenção: 0 é sucesso e qualquer outro valor é erro.
    sys.exit(main())
