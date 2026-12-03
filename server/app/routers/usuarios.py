# Usuários cadastrados (contas de login). Só admin enxerga; a senha nunca sai daqui (ver UsuarioOut).
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from .. import models, schemas
from ..database import get_db
from ..auth import exige_perfil

router = APIRouter(prefix="/usuarios", tags=["Usuários"])


@router.get("", response_model=list[schemas.UsuarioOut])
@router.get("/", response_model=list[schemas.UsuarioOut], include_in_schema=False)
def listar(limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0),
           db: Session = Depends(get_db), _=Depends(exige_perfil("admin"))):
    return db.query(models.Usuario).order_by(models.Usuario.nome).offset(offset).limit(limit).all()
