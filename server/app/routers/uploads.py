# Upload de imagens para eventos, cursos, histórias e parceiros (só admin).
# O arquivo vai para client/rsc/uploads e a resposta traz o caminho para pôr no campo "imagem".
import base64
import binascii
import os
import secrets
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from .. import schemas
from ..auth import exige_perfil

router = APIRouter(prefix="/uploads", tags=["Uploads"])

PASTA = Path(os.getenv("PASTA_UPLOADS") or
             Path(__file__).resolve().parents[3] / "client" / "rsc" / "uploads")
TAMANHO_MAXIMO = 2 * 1024 * 1024   # 2 MB depois de decodificado

# Confere o conteúdo de verdade (não só o tipo declarado): assinatura do arquivo -> extensão
ASSINATURAS = {
    "png": lambda b: b.startswith(b"\x89PNG\r\n\x1a\n"),
    "jpeg": lambda b: b.startswith(b"\xff\xd8\xff"),
    "webp": lambda b: b[:4] == b"RIFF" and b[8:12] == b"WEBP",
}
EXTENSOES = {"png": "png", "jpeg": "jpg", "webp": "webp"}


@router.post("/imagens", response_model=schemas.UploadOut, status_code=201)
def enviar_imagem(dados: schemas.UploadIn, _=Depends(exige_perfil("admin"))):
    cabecalho, _, conteudo64 = dados.imagem.partition(",")
    tipo = cabecalho.removeprefix("data:image/").split(";")[0]
    try:
        conteudo = base64.b64decode(conteudo64, validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(422, "Imagem inválida")
    if len(conteudo) > TAMANHO_MAXIMO:
        raise HTTPException(413, "Imagem maior que 2 MB")
    if not ASSINATURAS[tipo](conteudo):
        raise HTTPException(422, "O conteúdo não é uma imagem PNG, JPG ou WEBP")

    PASTA.mkdir(parents=True, exist_ok=True)
    nome = f"{secrets.token_hex(12)}.{EXTENSOES[tipo]}"
    (PASTA / nome).write_bytes(conteudo)
    return {"url": f"rsc/uploads/{nome}"}
