# Ambiente do Alembic: usa o engine e os modelos do próprio projeto.
import sys
from pathlib import Path

from alembic import context

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))   # raiz do projeto

from server.app import models  # noqa: E402,F401  (registra as tabelas no Base)
from server.app.database import Base, engine  # noqa: E402

TABELAS_ANTIGAS = {"teste_cursos", "teste_progresso_cursos", "teste_usuarios"}   # sem uso; não apagar


def _incluir(objeto, nome, tipo, refletido, _comparado):
    return not (tipo == "table" and refletido and nome in TABELAS_ANTIGAS)


def rodar():
    conexao = context.config.attributes.get("connection")
    if conexao is None:
        with engine.begin() as conexao:
            _rodar(conexao)
    else:
        _rodar(conexao)


def _rodar(conexao):
    context.configure(connection=conexao, target_metadata=Base.metadata,
                      render_as_batch=True,          # SQLite não tem ALTER COLUMN: o Alembic recria a tabela
                      include_object=_incluir, compare_type=False)
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    raise SystemExit("Modo offline não suportado: rode com um banco configurado.")
rodar()
