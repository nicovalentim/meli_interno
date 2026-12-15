# Cursos (página Desenvolvimento): o admin cadastra e edita; todos consultam.
# O progresso é de cada usuário logado (header X-Usuario-Id).
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from .. import models, schemas
from ..database import get_db
from ..auth import perfil_atual, exige_perfil, usuario_atual

router = APIRouter(prefix="/cursos", tags=["Cursos"])


def _titulo_livre(db: Session, titulo: str, exceto_id: int | None = None):
    existente = db.query(models.Curso).filter_by(titulo=titulo).first()
    if existente and existente.id != exceto_id:
        raise HTTPException(409, "Curso já cadastrado")


@router.post("", response_model=schemas.CursoOut, status_code=201)
@router.post("/", response_model=schemas.CursoOut, status_code=201, include_in_schema=False)
def criar(dados: schemas.CursoIn, db: Session = Depends(get_db), _=Depends(exige_perfil("admin"))):
    _titulo_livre(db, dados.titulo)
    curso = models.Curso(**dados.model_dump())
    db.add(curso)
    db.commit()
    db.refresh(curso)
    return curso


@router.get("", response_model=list[schemas.CursoOut])
@router.get("/", response_model=list[schemas.CursoOut], include_in_schema=False)
def listar(limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0),
           db: Session = Depends(get_db), _=Depends(perfil_atual)):
    return db.query(models.Curso).order_by(models.Curso.id).offset(offset).limit(limit).all()


@router.get("/progresso")
def progresso(db: Session = Depends(get_db), u: models.Usuario = Depends(usuario_atual)):
    """Quanto o usuário logado já fez de cada curso."""
    linhas = (db.query(models.ProgressoCurso).filter_by(usuario_id=u.id)
              .order_by(models.ProgressoCurso.curso_id).all())
    return [{"curso_id": l.curso_id, "modulos_concluidos": l.modulos_concluidos,
             "ultimo_acesso": l.ultimo_acesso.isoformat() if l.ultimo_acesso else None}
            for l in linhas]


@router.patch("/{curso_id}", response_model=schemas.CursoOut)
def editar(curso_id: int, dados: schemas.CursoPatch, db: Session = Depends(get_db),
           _=Depends(exige_perfil("admin"))):
    curso = db.get(models.Curso, curso_id)
    if not curso:
        raise HTTPException(404, "Curso não encontrado")
    campos = dados.model_dump(exclude_unset=True)
    if "titulo" in campos:
        _titulo_livre(db, campos["titulo"], curso_id)
    for campo, valor in campos.items():
        setattr(curso, campo, valor)
    db.commit()
    db.refresh(curso)
    return curso
