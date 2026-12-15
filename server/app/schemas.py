# Schemas (Pydantic)
from datetime import date, datetime
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator

StatusEvento = Literal["planejado", "realizado", "cancelado"]


PADRAO_EMAIL = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class Entrada(BaseModel):
    """Base dos dados que chegam na API: remove espaços no começo e no fim dos textos."""
    model_config = ConfigDict(str_strip_whitespace=True)


# ---------- Parceiros ----------
class ParceiroIn(Entrada):
    nome: str = Field(min_length=1, max_length=120)
    tipo: Optional[str] = Field(None, max_length=50)
    regiao: Optional[str] = Field(None, max_length=80)
    imagem: Optional[str] = Field(None, max_length=300)


class ParceiroOut(ParceiroIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


# ---------- Eventos ----------
class EventoIn(Entrada):
    nome: str = Field(min_length=1, max_length=120)
    data: date
    local: Optional[str] = Field(None, max_length=200)
    regiao: Optional[str] = Field(None, max_length=80)
    vagas: int = Field(0, ge=0)
    status: StatusEvento = "planejado"
    responsavel: Optional[str] = Field(None, max_length=80)
    parceiro_id: Optional[int] = Field(None, gt=0)
    imagem: Optional[str] = Field(None, max_length=300)


class EventoPatch(Entrada):
    """Edição parcial: só os campos enviados são alterados."""
    nome: Optional[str] = Field(None, min_length=1, max_length=120)
    data: Optional[date] = None
    local: Optional[str] = Field(None, max_length=200)
    regiao: Optional[str] = Field(None, max_length=80)
    vagas: Optional[int] = Field(None, ge=0)
    status: Optional[StatusEvento] = None
    responsavel: Optional[str] = Field(None, max_length=80)
    parceiro_id: Optional[int] = Field(None, gt=0)
    imagem: Optional[str] = Field(None, max_length=300)

    @field_validator("nome", "data", "vagas", "status")
    @classmethod
    def nao_pode_ser_nulo(cls, valor):
       
        if valor is None:
            raise ValueError("não pode ser nulo")
        return valor


class EventoOut(EventoIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    status: str 


# ---------- Leads ----------
class LeadIn(Entrada):
    nome: str = Field(min_length=1, max_length=120)
    email: Optional[str] = Field(None, max_length=120, pattern=PADRAO_EMAIL)
    evento_id: int = Field(gt=0)
    imagem: Optional[str] = Field(None, max_length=300)
    # LGPD: o lead só é gravado com o consentimento da pessoa, para uma finalidade informada
    consentimento: bool
    finalidade: str = Field("Contato sobre vagas e eventos do Mercado Livre", min_length=1, max_length=200)

    @field_validator("consentimento")
    @classmethod
    def exige_consentimento(cls, valor):
        if valor is not True:
            raise ValueError("é preciso o consentimento da pessoa (LGPD) para guardar os dados")
        return valor

    @field_validator("email", mode="before")
    @classmethod
    def email_vazio_vira_nulo(cls, valor):
        
        if isinstance(valor, str) and not valor.strip():
            return None
        return valor


class LeadOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nome: str
    email: Optional[str] = None
    evento_id: int
    imagem: Optional[str] = None
    consentimento: bool
    data_consentimento: Optional[datetime] = None
    finalidade: Optional[str] = None
    anonimizado_em: Optional[datetime] = None

# ---------- Login ----------
class LoginIn(Entrada):
    email: str = Field(max_length=120, pattern=PADRAO_EMAIL)
    senha: str = Field(min_length=6, max_length=128)

    @field_validator("email")
    @classmethod
    def email_minusculo(cls, valor):
        return valor.lower()


class LoginOut(BaseModel):
    token: str                     # JWT: mandar em "Authorization: Bearer <token>"
    id: int
    perfil: Literal["admin", "user"]
    nome: str
    email: str
    cargo: Optional[str] = None
    imagem: Optional[str] = None   # URL da foto (nunca o base64; ver routers/usuarios.py)


# ---------- Vagas ----------
ModalidadeVaga = Literal["presencial", "híbrido", "remoto"]
StatusVaga = Literal["aberta", "encerrada"]


class VagaIn(Entrada):
    titulo: str = Field(min_length=1, max_length=120)
    area: Optional[str] = Field(None, max_length=80)
    local: Optional[str] = Field(None, max_length=200)
    regiao: Optional[str] = Field(None, max_length=80)
    modalidade: ModalidadeVaga = "presencial"
    status: StatusVaga = "aberta"


class VagaOut(VagaIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    modalidade: str
    status: str
    data_publicacao: Optional[date] = None


class VagaPatch(Entrada):
    """Edição parcial: só os campos enviados são alterados."""
    titulo: Optional[str] = Field(None, min_length=1, max_length=120)
    area: Optional[str] = Field(None, max_length=80)
    local: Optional[str] = Field(None, max_length=200)
    regiao: Optional[str] = Field(None, max_length=80)
    modalidade: Optional[ModalidadeVaga] = None
    status: Optional[StatusVaga] = None

    @field_validator("titulo", "modalidade", "status")
    @classmethod
    def nao_pode_ser_nulo(cls, valor):
        if valor is None:
            raise ValueError("não pode ser nulo")
        return valor


# NOVO
# ---------- Cursos ----------
class CursoIn(Entrada):
    titulo: str = Field(min_length=1, max_length=120)
    modulos: int = Field(ge=1)
    tempo_conclusao: int = Field(ge=1)  # em minutos
    imagem: Optional[str] = Field(None, max_length=300)


class CursoPatch(Entrada):
    """Edição parcial: só os campos enviados são alterados."""
    titulo: Optional[str] = Field(None, min_length=1, max_length=120)
    modulos: Optional[int] = Field(None, ge=1)
    tempo_conclusao: Optional[int] = Field(None, ge=1)
    imagem: Optional[str] = Field(None, max_length=300)

    @field_validator("titulo", "modulos", "tempo_conclusao")
    @classmethod
    def nao_pode_ser_nulo(cls, valor):
        if valor is None:
            raise ValueError("não pode ser nulo")
        return valor


class CursoOut(CursoIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


# ---------- Perfil (dados de quem está logado) ----------
class PerfilPatch(Entrada):
    """Edição parcial do próprio perfil (nome e foto): o cargo não é editável."""
    nome: Optional[str] = Field(None, min_length=1, max_length=120)
    imagem: Optional[str] = Field(None, max_length=300)

    @field_validator("nome")
    @classmethod
    def nome_nao_pode_ser_nulo(cls, valor):
        if valor is None:
            raise ValueError("não pode ser nulo")
        return valor


# NOVO
# ---------- Usuários (listagem; nunca devolve a senha) ----------
class UsuarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nome: str
    email: str
    perfil: str
    imagem: Optional[str] = None


# ---------- Edição parcial (PATCH) ----------
# Só os campos enviados mudam. Campos obrigatórios no cadastro não podem virar nulos.
def _nao_nulo(valor):
    if valor is None:
        raise ValueError("não pode ser nulo")
    return valor


class ParceiroPatch(Entrada):
    nome: Optional[str] = Field(None, min_length=1, max_length=120)
    tipo: Optional[str] = Field(None, max_length=50)
    regiao: Optional[str] = Field(None, max_length=80)
    imagem: Optional[str] = Field(None, max_length=300)

    _nome = field_validator("nome")(_nao_nulo)


class VagaPatch(Entrada):
    titulo: Optional[str] = Field(None, min_length=1, max_length=120)
    area: Optional[str] = Field(None, max_length=80)
    local: Optional[str] = Field(None, max_length=200)
    regiao: Optional[str] = Field(None, max_length=80)
    modalidade: Optional[ModalidadeVaga] = None
    status: Optional[StatusVaga] = None

    _obrigatorios = field_validator("titulo", "modalidade", "status")(_nao_nulo)


class CursoPatch(Entrada):
    titulo: Optional[str] = Field(None, min_length=1, max_length=120)
    modulos: Optional[int] = Field(None, ge=1)
    tempo_conclusao: Optional[int] = Field(None, ge=1)
    imagem: Optional[str] = Field(None, max_length=300)

    _obrigatorios = field_validator("titulo", "modulos", "tempo_conclusao")(_nao_nulo)


# ---------- Perfil do usuário logado ----------
class PerfilOut(BaseModel):
    nome: str
    emprego: Optional[str] = None   # é o cargo; o front (perfil.js) usa esse nome
    imagem: Optional[str] = None    # URL da foto
    eventos_atendidos: int = 0
    vagas_candidatadas: int = 0


class PerfilPatch(Entrada):
    nome: Optional[str] = Field(None, min_length=1, max_length=120)
    emprego: Optional[str] = Field(None, max_length=120)
    imagem: Optional[str] = Field(None, max_length=300)   # URL ou caminho; para enviar arquivo use PUT /perfil/imagem

    _nome = field_validator("nome")(_nao_nulo)


class ImagemIn(BaseModel):
    """Foto enviada pelo front, já reduzida (256x256), como data URL base64."""
    imagem: str = Field(max_length=400_000,
                        pattern=r"^data:image/(png|jpeg|webp);base64,[A-Za-z0-9+/=]+$")


# ---------- Histórias (Comunidade) ----------
class HistoriaIn(Entrada):
    titulo: str = Field(min_length=1, max_length=120)
    autor: str = Field(min_length=1, max_length=120)
    time: Optional[str] = Field(None, max_length=120)
    imagem: Optional[str] = Field(None, max_length=300)


class HistoriaPatch(Entrada):
    titulo: Optional[str] = Field(None, min_length=1, max_length=120)
    autor: Optional[str] = Field(None, min_length=1, max_length=120)
    time: Optional[str] = Field(None, max_length=120)
    imagem: Optional[str] = Field(None, max_length=300)

    _obrigatorios = field_validator("titulo", "autor")(_nao_nulo)


class HistoriaOut(HistoriaIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    data_publicacao: Optional[date] = None


# ---------- Upload de imagens ----------
class UploadIn(BaseModel):
    """Imagem como data URL base64 (o front já reduz antes de enviar)."""
    imagem: str = Field(max_length=4_000_000,
                        pattern=r"^data:image/(png|jpeg|webp);base64,[A-Za-z0-9+/=]+$")


class UploadOut(BaseModel):
    url: str   # caminho para usar no campo "imagem" (ex.: rsc/uploads/abc123.jpg)
