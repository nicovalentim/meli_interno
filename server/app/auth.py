# Login com JWT: POST /login devolve um token assinado; o front manda "Authorization: Bearer <token>".
# O perfil (admin/user) é lido do banco a cada requisição, então mudar o perfil de alguém vale na hora.
import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from . import models
from .database import get_db

PERFIS = {"admin", "user"}
ALGORITMO = "HS256"
VALIDADE = timedelta(hours=int(os.getenv("JWT_HORAS", "8")))
ARQUIVO_SEGREDO = Path(__file__).resolve().parent.parent / ".segredo_jwt"


def _segredo() -> str:
    """JWT_SEGREDO do ambiente (use em produção). Sem ele, gera um e guarda em server/.segredo_jwt,
    para os tokens continuarem válidos quando o servidor reinicia."""
    if os.getenv("JWT_SEGREDO"):
        if len(os.environ["JWT_SEGREDO"]) < 32:
            print("Aviso: JWT_SEGREDO com menos de 32 caracteres é fraco. Gere um com: "
                  "python -c \"import secrets; print(secrets.token_hex(32))\"")
        return os.environ["JWT_SEGREDO"]
    salvo = _ler_segredo_salvo()
    if len(salvo) >= 32:
        return salvo
    # não existe, ou ficou vazio/incompleto: gera outro. Grava num temporário e troca de uma vez (atômico),
    # para que dois processos subindo juntos nunca leiam um arquivo pela metade.
    temporario = ARQUIVO_SEGREDO.with_name(f"{ARQUIVO_SEGREDO.name}.{os.getpid()}.tmp")
    temporario.write_text(secrets.token_hex(32), encoding="utf-8")
    os.replace(temporario, ARQUIVO_SEGREDO)
    return _ler_segredo_salvo()   # se outro processo gravou junto, todos ficam com o mesmo


def _ler_segredo_salvo() -> str:
    try:
        return ARQUIVO_SEGREDO.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        return ""


SEGREDO = _segredo()
_bearer = HTTPBearer(auto_error=False, description="Token devolvido por POST /login")


def criar_token(usuario: models.Usuario) -> str:
    agora = datetime.now(timezone.utc)
    dados = {"sub": str(usuario.id), "perfil": usuario.perfil, "iat": agora, "exp": agora + VALIDADE}
    return jwt.encode(dados, SEGREDO, algorithm=ALGORITMO)


def _nao_autenticado(detalhe: str):
    return HTTPException(status_code=401, detail=detalhe, headers={"WWW-Authenticate": "Bearer"})


def usuario_atual(credenciais: HTTPAuthorizationCredentials | None = Depends(_bearer),
                  db: Session = Depends(get_db)) -> models.Usuario:
    if credenciais is None:
        raise _nao_autenticado("Faça login para continuar")
    try:
        dados = jwt.decode(credenciais.credentials, SEGREDO, algorithms=[ALGORITMO],
                           options={"require": ["sub", "exp"]})
        usuario = db.get(models.Usuario, int(dados["sub"]))
    except jwt.ExpiredSignatureError:
        raise _nao_autenticado("Sessão expirada: faça login novamente")
    except (jwt.InvalidTokenError, ValueError):
        raise _nao_autenticado("Token inválido: faça login novamente")
    if not usuario or usuario.perfil not in PERFIS:
        raise _nao_autenticado("Usuário não encontrado: faça login novamente")
    return usuario


def perfil_atual(usuario: models.Usuario = Depends(usuario_atual)) -> str:
    return usuario.perfil


def exige_perfil(*permitidos: str):
    """Cria uma dependência que só deixa passar os perfis permitidos."""

    def checa(perfil: str = Depends(perfil_atual)):
        if perfil not in permitidos:
            raise HTTPException(status_code=403, detail="Seu perfil não tem acesso a este recurso")
        return perfil

    return checa


def gerar_hash_senha(senha: str) -> str:
    sal = secrets.token_bytes(16)
    resumo = hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), sal, 200_000)
    return f"{sal.hex()}${resumo.hex()}"


def confere_senha(senha: str, guardado: str) -> bool:
    try:
        sal_hex, resumo_hex = guardado.split("$")
        sal, esperado = bytes.fromhex(sal_hex), bytes.fromhex(resumo_hex)
    except ValueError:
        return False
    resumo = hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), sal, 200_000)
    return hmac.compare_digest(resumo, esperado)
