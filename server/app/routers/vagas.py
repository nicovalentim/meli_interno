# Vagas de emprego: o admin cadastra na página Administrativo; qualquer perfil consulta.
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from .. import models, schemas
from ..database import get_db
from ..auth import perfil_atual, exige_perfil

router = APIRouter(prefix="/vagas", tags=["Vagas"])


@router.post("", response_model=schemas.VagaOut, status_code=201)
@router.post("/", response_model=schemas.VagaOut, status_code=201, include_in_schema=False)
def criar(dados: schemas.VagaIn, db: Session = Depends(get_db), _=Depends(exige_perfil("admin"))):
    vaga = models.Vaga(**dados.model_dump())
    db.add(vaga)
    db.commit()
    db.refresh(vaga)
    return vaga


@router.get("", response_model=list[schemas.VagaOut])
@router.get("/", response_model=list[schemas.VagaOut], include_in_schema=False)
def listar(regiao: Optional[str] = None,
           area: Optional[str] = None,
           status: Optional[schemas.StatusVaga] = None,
           limit: int = Query(100, ge=1, le=500),
           offset: int = Query(0, ge=0),
           db: Session = Depends(get_db), _=Depends(perfil_atual)):
    q = db.query(models.Vaga)
    if regiao:
        q = q.filter(models.Vaga.regiao == regiao)
    if area:
        q = q.filter(models.Vaga.area == area)
    if status:
        q = q.filter(models.Vaga.status == status)
    return q.order_by(models.Vaga.data_publicacao.desc(), models.Vaga.id.desc()).offset(offset).limit(limit).all()


@router.patch("/{vaga_id}", response_model=schemas.VagaOut)
def editar(vaga_id: int, dados: schemas.VagaPatch, db: Session = Depends(get_db),
           _=Depends(exige_perfil("admin"))):
    vaga = db.get(models.Vaga, vaga_id)
    if not vaga:
        raise HTTPException(404, "Vaga não encontrada")
<<<<<<< HEAD
    for campo, valor in dados.model_dump(exclude_unset=True).items():  # só o que foi enviado
=======
    for campo, valor in dados.model_dump(exclude_unset=True).items():
>>>>>>> 72e16eb5870e88f0712b204a423b528a82f4368d
        setattr(vaga, campo, valor)
    db.commit()
    db.refresh(vaga)
    return vaga
