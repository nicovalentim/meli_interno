# Leads (candidatos captados em eventos). Dados pessoais: só admin acessa.
# LGPD:
#   - só grava com consentimento (consentimento=true) e guarda quando foi dado e para qual finalidade;
#   - GET /leads/{id}: o que o portal guarda sobre a pessoa (direito de acesso);
#   - POST /leads/{id}/anonimizar: apaga nome, e-mail e foto, mantendo o lead nas contagens;
#   - DELETE /leads/{id}: apaga de vez (direito de eliminação);
#   - retenção: leads mais antigos que LEADS_RETENCAO_DIAS (padrão 730) são anonimizados ao iniciar
#     o servidor e por POST /leads/retencao.
import os
from datetime import date, datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from .. import models, schemas
from ..database import SessionLocal, get_db
from ..auth import exige_perfil

router = APIRouter(prefix="/leads", tags=["Leads"])

SO_ADMIN = exige_perfil("admin")
NOME_ANONIMO = "Pessoa anonimizada"


def dias_de_retencao() -> int:
    return int(os.getenv("LEADS_RETENCAO_DIAS", "730"))


def _acha(db: Session, lead_id: int) -> models.Lead:
    lead = db.get(models.Lead, lead_id)
    if not lead:
        raise HTTPException(404, "Lead não encontrado")
    return lead


def _anonimizar(lead: models.Lead, quando: datetime):
    lead.nome = NOME_ANONIMO
    lead.email = None
    lead.imagem = None
    lead.anonimizado_em = quando


def anonimizar_vencidos(db: Session, dias: int | None = None, hoje: date | None = None) -> int:
    """Anonimiza leads cujo consentimento (ou, sem ele, a data do evento) passou do prazo de retenção."""
    dias = dias_de_retencao() if dias is None else dias
    limite = (hoje or date.today()) - timedelta(days=dias)
    agora = datetime.now()
    total = 0
    pendentes = (db.query(models.Lead).join(models.Evento)
                 .filter(models.Lead.anonimizado_em.is_(None)).all())
    for lead in pendentes:
        referencia = lead.data_consentimento.date() if lead.data_consentimento else lead.evento.data
        if referencia < limite:
            _anonimizar(lead, agora)
            total += 1
    db.commit()
    return total


def aplicar_retencao_ao_iniciar():
    db = SessionLocal()
    try:
        total = anonimizar_vencidos(db)
        if total:
            print(f"LGPD: {total} lead(s) anonimizado(s) por passar de {dias_de_retencao()} dias.")
    except Exception as erro:   # o servidor sobe mesmo assim
        db.rollback()
        print(f"LGPD: não foi possível aplicar a retenção de leads ({erro}).")
    finally:
        db.close()


@router.post("", response_model=schemas.LeadOut, status_code=201)
@router.post("/", response_model=schemas.LeadOut, status_code=201, include_in_schema=False)
def criar(dados: schemas.LeadIn, db: Session = Depends(get_db), _=Depends(SO_ADMIN)):
    if not db.get(models.Evento, dados.evento_id):
        raise HTTPException(404, "Evento não existe")
    lead = models.Lead(**dados.model_dump(), data_consentimento=datetime.now())
    db.add(lead)
    db.commit()
    db.refresh(lead)
    return lead


@router.get("", response_model=list[schemas.LeadOut])
@router.get("/", response_model=list[schemas.LeadOut], include_in_schema=False)
def listar(evento_id: Optional[int] = None, incluir_anonimizados: bool = True,
           limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0),
           db: Session = Depends(get_db), _=Depends(SO_ADMIN)):
    q = db.query(models.Lead)
    if evento_id is not None:
        q = q.filter(models.Lead.evento_id == evento_id)
    if not incluir_anonimizados:
        q = q.filter(models.Lead.anonimizado_em.is_(None))
    return q.order_by(models.Lead.id).offset(offset).limit(limit).all()

<<<<<<< HEAD
=======

@router.post("/retencao")
def aplicar_retencao(db: Session = Depends(get_db), _=Depends(SO_ADMIN)):
    """Anonimiza agora os leads que passaram do prazo de retenção."""
    return {"anonimizados": anonimizar_vencidos(db), "dias_de_retencao": dias_de_retencao()}


@router.get("/{lead_id}", response_model=schemas.LeadOut)
def buscar(lead_id: int, db: Session = Depends(get_db), _=Depends(SO_ADMIN)):
    """Tudo o que o portal guarda sobre a pessoa (para responder a um pedido de acesso)."""
    return _acha(db, lead_id)


@router.post("/{lead_id}/anonimizar", response_model=schemas.LeadOut)
def anonimizar(lead_id: int, db: Session = Depends(get_db), _=Depends(SO_ADMIN)):
    lead = _acha(db, lead_id)
    if lead.anonimizado_em is None:
        _anonimizar(lead, datetime.now())
        db.commit()
        db.refresh(lead)
    return lead


>>>>>>> 72e16eb5870e88f0712b204a423b528a82f4368d
@router.delete("/{lead_id}", status_code=204)
def deletar(lead_id: int, db: Session = Depends(get_db), _=Depends(SO_ADMIN)):
    # Também é o que permite excluir um evento que já tem leads.
    db.delete(_acha(db, lead_id))
    db.commit()
