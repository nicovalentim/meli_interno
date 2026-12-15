# Usuários cadastrados (contas de login) e o perfil de quem está logado.
# A senha nunca sai daqui. A foto pode ser uma URL/caminho ou a própria imagem (data URL base64,
# enviada por PUT /perfil/imagem); nesse caso a API devolve /usuarios/{id}/imagem no lugar do base64.
import base64
import binascii
import hashlib
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session
from .. import models, schemas
from ..database import get_db
from ..auth import exige_perfil, usuario_atual

router = APIRouter(tags=["Usuários"])


def url_imagem(usuario: models.Usuario):
    """URL que o front coloca no <img>. Foto enviada (base64) vira /usuarios/{id}/imagem?v=..."""
    imagem = usuario.imagem
    if not imagem:
        return None
    if imagem.startswith("data:"):
        versao = hashlib.sha1(imagem.encode()).hexdigest()[:10]   # muda quando a foto muda (evita cache velho)
        return f"/usuarios/{usuario.id}/imagem?v={versao}"
    return imagem


def _perfil(u: models.Usuario):
    return schemas.PerfilOut(nome=u.nome, emprego=u.cargo, imagem=url_imagem(u),
                             eventos_atendidos=u.eventos_atendidos or 0,
                             vagas_candidatadas=u.vagas_candidatadas or 0)


@router.get("/usuarios", response_model=list[schemas.UsuarioOut])
@router.get("/usuarios/", response_model=list[schemas.UsuarioOut], include_in_schema=False)
def listar(limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0),
           db: Session = Depends(get_db), _=Depends(exige_perfil("admin"))):
    usuarios = db.query(models.Usuario).order_by(models.Usuario.nome).offset(offset).limit(limit).all()
    return [schemas.UsuarioOut(id=u.id, nome=u.nome, email=u.email, perfil=u.perfil, imagem=url_imagem(u))
            for u in usuarios]


@router.get("/usuarios/{usuario_id}/imagem")
def imagem_do_usuario(usuario_id: int, db: Session = Depends(get_db)):
    """Sem login de propósito: uma tag <img> não consegue mandar headers."""
    u = db.get(models.Usuario, usuario_id)
    if not u or not u.imagem or not u.imagem.startswith("data:"):
        raise HTTPException(404, "Sem imagem")
    cabecalho, _, dados = u.imagem.partition(",")
    tipo = cabecalho.removeprefix("data:").split(";")[0]
    try:
        conteudo = base64.b64decode(dados, validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(404, "Imagem inválida")
    return Response(conteudo, media_type=tipo, headers={"Cache-Control": "private, max-age=86400"})


@router.get("/perfil", response_model=schemas.PerfilOut)
def meu_perfil(u: models.Usuario = Depends(usuario_atual)):
    """Dados do perfil (perfil.js). "emprego" é o cargo."""
    return _perfil(u)


@router.patch("/perfil", response_model=schemas.PerfilOut)
def editar_perfil(dados: schemas.PerfilPatch, u: models.Usuario = Depends(usuario_atual),
                  db: Session = Depends(get_db)):
    """Nome, cargo e foto (URL ou caminho). Só os campos enviados mudam."""
    campos = dados.model_dump(exclude_unset=True)
    if "nome" in campos:
        u.nome = campos["nome"]
    if "emprego" in campos:
        u.cargo = campos["emprego"] or None
    if "imagem" in campos and campos["imagem"] != url_imagem(u):   # a URL da foto enviada volta igual: não apaga
        u.imagem = campos["imagem"] or None
    db.commit()
    return _perfil(u)


@router.put("/perfil/imagem", response_model=schemas.PerfilOut)
def trocar_foto(dados: schemas.ImagemIn, u: models.Usuario = Depends(usuario_atual),
                db: Session = Depends(get_db)):
    """Recebe a foto já reduzida pelo front (data URL base64) e guarda no banco."""
    u.imagem = dados.imagem
    db.commit()
    return _perfil(u)
