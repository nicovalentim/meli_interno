# Migrações do banco com Alembic (server/alembic/versions). Roda ao iniciar o servidor:
#   - banco novo ou já controlado pelo Alembic: aplica o que faltar (upgrade head);
#   - banco criado antes do Alembic (sem a tabela alembic_version): ajusta para o esquema da
#     migração 0001, marca como 0001 (stamp) e aplica as seguintes.
# Para criar uma migração nova depois de mudar models.py, na raiz do projeto:
#     alembic -c server/alembic.ini revision --autogenerate -m "descricao"
import os
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, text

from . import models
from .database import SQLITE, Base, engine

ARQUIVO_INI = Path(__file__).resolve().parent.parent / "alembic.ini"
REVISAO_INICIAL = "0001"

# Tabelas que a migração 0001 cria (as que existiam antes do Alembic)
TABELAS_0001 = [models.Parceiro, models.Evento, models.Lead, models.Usuario, models.Vaga,
                models.Curso, models.ProgressoCurso]

# Colunas que versões antigas não tinham: tabela -> {coluna: tipo SQL}
COLUNAS_ANTIGAS = {
    "parceiros": {"imagem": "VARCHAR(300)"},
    "eventos": {"imagem": "VARCHAR(300)"},
    "leads": {"imagem": "VARCHAR(300)"},
    "usuarios": {"cargo": "VARCHAR(120)", "eventos_atendidos": "INTEGER", "vagas_candidatadas": "INTEGER"},
}

# Versões antigas guardavam os cursos numa tabela só de teste (teste_cursos)
COPIA_CURSOS = ("INSERT INTO cursos (id, titulo, modulos, tempo_conclusao, imagem) "
                "SELECT id, titulo, modulos, tempo_conclusao, imagem FROM teste_cursos")


def _config(conexao) -> Config:
    config = Config(str(ARQUIVO_INI))
    config.attributes["connection"] = conexao
    return config


def _ajustar_banco_antigo(conexao) -> bool:
    """Deixa um banco anterior ao Alembic igual ao esquema da 0001. Devolve False se não deu (MySQL)."""
    Base.metadata.create_all(bind=conexao, tables=[t.__table__ for t in TABELAS_0001])

    banco = inspect(conexao)
    tabelas = set(banco.get_table_names())
    comandos = []
    for tabela, colunas in COLUNAS_ANTIGAS.items():
        existentes = {c["name"] for c in banco.get_columns(tabela)}
        comandos += [f"ALTER TABLE {tabela} ADD COLUMN {coluna} {tipo}"
                     for coluna, tipo in colunas.items() if coluna not in existentes]

    if not SQLITE:
        imagem = next(c for c in banco.get_columns("usuarios") if c["name"] == "imagem")
        if "TEXT" not in str(imagem["type"]).upper():
            comandos.append("ALTER TABLE usuarios MODIFY imagem MEDIUMTEXT")   # foto enviada não cabe em 300
        if comandos:
            print("Banco MySQL anterior ao Alembic (não alterado). Rode no banco e reinicie:")
            for comando in comandos:
                print(f"    {comando};")
            return False

    for comando in comandos:
        conexao.execute(text(comando))
    if comandos:
        print(f"Banco antigo: {len(comandos)} coluna(s) acrescentada(s).")

    if "teste_cursos" in tabelas and not conexao.execute(text("SELECT 1 FROM cursos LIMIT 1")).first():
        copiados = conexao.execute(text(COPIA_CURSOS)).rowcount
        if copiados:
            print(f"Banco antigo: {copiados} curso(s) copiado(s) de teste_cursos para cursos.")
    return True


def atualizar_banco():
    """Aplica as migrações pendentes. Se falhar, o erro aparece e o servidor não sobe com o banco errado."""
    with engine.begin() as conexao:
        tabelas = set(inspect(conexao).get_table_names())
        config = _config(conexao)

        if "alembic_version" not in tabelas and "usuarios" in tabelas:
            if not _ajustar_banco_antigo(conexao):
                return
            command.stamp(config, REVISAO_INICIAL)
            print(f"Banco antigo marcado como versão {REVISAO_INICIAL} do Alembic.")

        command.upgrade(config, "head")


if os.getenv("PULAR_MIGRACOES") == "1":   # para rodar o alembic na mão sem o servidor migrar junto
    atualizar_banco = lambda: None  # noqa: E731
