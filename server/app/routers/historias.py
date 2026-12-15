# Histórias da página Comunidade: o admin cadastra, edita e apaga; todos consultam.
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from .. import models, schemas
from ..database import get_db
from ..auth import perfil_atual, exige_perfil

router = APIRouter(prefix="/historias", tags=["Histórias"])

SO_ADMIN = exige_perfil("admin")


def _acha(db: Session, historia_id: int) -> models.Historia:
    historia = db.get(models.Historia, historia_id)
    if not historia:
        raise HTTPException(404, "História não encontrada")
    return historia


@router.get("", response_model=list[schemas.HistoriaOut])
@router.get("/", response_model=list[schemas.HistoriaOut], include_in_schema=False)
def listar(limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0),
           db: Session = Depends(get_db), _=Depends(perfil_atual)):
    return (db.query(models.Historia)
            .order_by(models.Historia.data_publicacao.desc(), models.Historia.id.desc())
            .offset(offset).limit(limit).all())


@router.post("", response_model=schemas.HistoriaOut, status_code=201)
@router.post("/", response_model=schemas.HistoriaOut, status_code=201, include_in_schema=False)
def criar(dados: schemas.HistoriaIn, db: Session = Depends(get_db), _=Depends(SO_ADMIN)):
    historia = models.Historia(**dados.model_dump())
    db.add(historia)
    db.commit()
    db.refresh(historia)
    return historia


@router.patch("/{historia_id}", response_model=schemas.HistoriaOut)
def editar(historia_id: int, dados: schemas.HistoriaPatch, db: Session = Depends(get_db),
           _=Depends(SO_ADMIN)):
    historia = _acha(db, historia_id)
    for campo, valor in dados.model_dump(exclude_unset=True).items():
        setattr(historia, campo, valor)
    db.commit()
    db.refresh(historia)
    return historia


@router.delete("/{historia_id}", status_code=204)
def apagar(historia_id: int, db: Session = Depends(get_db), _=Depends(SO_ADMIN)):
    db.delete(_acha(db, historia_id))
    db.commit()
