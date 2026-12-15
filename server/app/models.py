# Tabelas do banco (SQLAlchemy).
from datetime import date
from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship
from .database import Base


class Parceiro(Base):
    __tablename__ = "parceiros"
    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(120), nullable=False, unique=True)
    tipo = Column(String(50))  # ex: instituição de ensino, empresa, ong
    regiao = Column(String(80))
    imagem = Column(String(300))  # URL da imagem (ex: /rsc/imagens/comunidade.png)


class Evento(Base):
    __tablename__ = "eventos"
    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(120), nullable=False)
    data = Column(Date, nullable=False)
    local = Column(String(200))
    regiao = Column(String(80))   # usado no mapeamento de cobertura
    vagas = Column(Integer, default=0)
    status = Column(String(30), default="planejado")  # planejado, realizado, cancelado
    responsavel = Column(String(80))
    parceiro_id = Column(Integer, ForeignKey("parceiros.id"), nullable=True)
    imagem = Column(String(300))  # URL da imagem

    parceiro = relationship("Parceiro")
    leads = relationship("Lead", back_populates="evento")


class Lead(Base):
    __tablename__ = "leads"
    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(120), nullable=False)
    email = Column(String(120))
    evento_id = Column(Integer, ForeignKey("eventos.id"), nullable=False)
    imagem = Column(String(300))  # URL da imagem
    # LGPD: base legal (consentimento), quando foi dado e para quê; anonimizado_em marca quem já foi apagado
    consentimento = Column(Boolean, nullable=False, default=False, server_default="0")
    data_consentimento = Column(DateTime)
    finalidade = Column(String(200))
    anonimizado_em = Column(DateTime)

    evento = relationship("Evento", back_populates="leads")

# ADICIONADO
class Usuario(Base):
    __tablename__ = "usuarios"
    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(120), nullable=False)
    email = Column(String(120), nullable=False, unique=True, index=True)
    senha_hash = Column(String(300), nullable=False)
    perfil = Column(String(20), nullable=False)  # "admin" ou "user"
    cargo = Column(String(120))
    # URL/caminho da foto (ex: /rsc/icones/avatar.png) ou a própria foto enviada, como data URL base64
    imagem = Column(Text)
    eventos_atendidos = Column(Integer, default=0)
    vagas_candidatadas = Column(Integer, default=0)


# NOVO: vagas de emprego (cadastradas na página Administrativo, mostradas na página Carreiras)
class Vaga(Base):
    __tablename__ = "vagas"
    id = Column(Integer, primary_key=True, index=True)
    titulo = Column(String(120), nullable=False)
    area = Column(String(80))        # ex: Dados, Tecnologia, Operações
    local = Column(String(200))
    regiao = Column(String(80))
    modalidade = Column(String(30), default="presencial")   # presencial, híbrido, remoto
    status = Column(String(30), default="aberta")           # aberta, encerrada
    data_publicacao = Column(Date, default=date.today)


# Cursos (cadastrados pelo admin na página Desenvolvimento)
class Curso(Base):
    __tablename__ = "cursos"
    id = Column(Integer, primary_key=True, index=True)
    titulo = Column(String(120), nullable=False, unique=True)
    modulos = Column(Integer, nullable=False)
    tempo_conclusao = Column(Integer, nullable=False)   # em minutos
    imagem = Column(String(300))                        # URL da imagem do curso


# Quanto cada usuário já fez de cada curso
class ProgressoCurso(Base):
    __tablename__ = "progresso_cursos"
    __table_args__ = (UniqueConstraint("usuario_id", "curso_id"),)
    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False, index=True)
    curso_id = Column(Integer, ForeignKey("cursos.id"), nullable=False)
    modulos_concluidos = Column(Integer, nullable=False, default=0)
    ultimo_acesso = Column(Date)


# Histórias da página Comunidade (cadastradas pelo admin)
class Historia(Base):
    __tablename__ = "historias"
    id = Column(Integer, primary_key=True, index=True)
    titulo = Column(String(120), nullable=False)
    autor = Column(String(120), nullable=False)
    time = Column(String(120))                 # área/time de quem conta a história
    imagem = Column(String(300))               # URL ou caminho em client/rsc
    data_publicacao = Column(Date, default=date.today)
