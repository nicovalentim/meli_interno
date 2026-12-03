# Tabelas do banco (SQLAlchemy).
from datetime import date
from sqlalchemy import Column, Integer, String, Date, ForeignKey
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

    evento = relationship("Evento", back_populates="leads")

# ADICIONADO
class Usuario(Base):
    __tablename__ = "usuarios"
    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(120), nullable=False)
    email = Column(String(120), nullable=False, unique=True, index=True)
    senha_hash = Column(String(300), nullable=False)
    perfil = Column(String(20), nullable=False)  # "admin" ou "user"
    imagem = Column(String(300))  # URL da imagem de perfil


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
