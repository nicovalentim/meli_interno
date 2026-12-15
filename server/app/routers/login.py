# Login: confere e-mail e senha e devolve o token (JWT) e os dados do usuário.
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from .. import models, schemas
from ..auth import confere_senha, criar_token, gerar_hash_senha
from ..database import get_db
from .usuarios import url_imagem

router = APIRouter(prefix="/login", tags=["Login"])

# hash de uma senha qualquer: gasta o mesmo tempo quando o e-mail não existe (não revela quais e-mails existem)
HASH_FALSO = gerar_hash_senha("senha-que-ninguem-usa")


@router.post("", response_model=schemas.LoginOut)
@router.post("/", response_model=schemas.LoginOut, include_in_schema=False)
def entrar(dados: schemas.LoginIn, db: Session = Depends(get_db)):
    usuario = db.query(models.Usuario).filter_by(email=dados.email).first()
    senha_certa = confere_senha(dados.senha, usuario.senha_hash if usuario else HASH_FALSO)

    if not usuario or not senha_certa:
        raise HTTPException(401, "E-mail ou senha incorretos")
    return schemas.LoginOut(token=criar_token(usuario), id=usuario.id, perfil=usuario.perfil, nome=usuario.nome, email=usuario.email,
                            cargo=usuario.cargo, imagem=url_imagem(usuario))
