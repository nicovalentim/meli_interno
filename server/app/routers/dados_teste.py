# Dados de teste para conferir as páginas do front end. Arquivo separado, só para desenvolvimento.
#
# COMO LIGAR: o main.py tem um bloco "DADOS DE TESTE" (3 linhas de código) que faz duas coisas:
#     dados_teste.popular_ao_iniciar()       -> ao rodar app.py, grava no banco o que ainda não existe
#     app.include_router(dados_teste.router) -> liga as rotas deste arquivo (lista abaixo)
#
# ROTA DESTE ARQUIVO
#   Dados de teste (manual):
#     POST /dados-teste               -> acrescenta o que ainda não existe
#     POST /dados-teste?limpar=true   -> APAGA tudo o que é de teste e recria do zero
#         Header obrigatório: X-Perfil: admin
#         Pelo navegador: http://127.0.0.1:8000/docs -> seção "Dados de teste" -> Try it out
#   Contas de login de teste (tabela usuarios, senhas guardadas com hash):
#     admin@exemplo.com / admin123   -> perfil admin (vê tudo e acessa a página Administrativo)
#     user@exemplo.com  / user123    -> perfil user  (só consulta; não vê a página Administrativo)
#   Cursos, progresso e perfil agora têm rotas próprias (routers/cursos.py e routers/usuarios.py);
#   este arquivo só grava os exemplos nas tabelas cursos, progresso_cursos e usuarios.
#
# IMAGENS: parceiros, eventos, leads, cursos e perfis têm a coluna `imagem` (URL ou caminho a partir
# da raiz do site, ex.: "/rsc/imagens/comunidade.png"). Para dar uma imagem diferente a cada item,
# troque o último valor de cada linha das listas PARCEIROS, eventos_de_teste(), LEADS e CURSOS
# (em CONTAS é o 6º valor). Os valores de exemplo usam arquivos que já existem em client/rsc; alguns itens
# ficam com None de propósito, para testar a imagem padrão do front end.
# Itens que já estavam no banco e sem imagem recebem a do exemplo ao reiniciar (nunca sobrescreve
# uma imagem que já esteja preenchida).
#
# SEMESTRES: as datas dos eventos planejados e realizados são espalhadas por vários semestres
# (1º semestre = janeiro a junho, 2º = julho a dezembro), sempre em relação a hoje, para dar o que
# separar em qualquer época do ano. Eventos que já estão no banco mantêm a data antiga; para
# redistribuir, use POST /dados-teste?limpar=true (ou apague o arquivo do banco, meli_ta.db).
#
# O QUE É GRAVADO
#   parceiros, eventos, leads (com consentimento LGPD), vagas, cursos, histórias, progresso dos cursos (por conta) e as 2 contas de login,
#   com cargo e indicadores do perfil. Tudo nas tabelas de models.py.
#   Para ver o outro perfil, saia (menu do avatar -> Sair) e entre com a outra conta de teste.
#
# AO INICIAR (automático): depois que o main.py cria as tabelas, grava tudo isso. Só acrescenta o que
# falta (pode reiniciar à vontade, não duplica) e nunca impede o servidor de subir: se algo falhar,
# só avisa no terminal.
#     DADOS_TESTE=0   -> desliga a gravação automática (as rotas continuam disponíveis)
#
# SEGURANÇA: com MySQL (variável DB_USER definida) nada é gravado, nem ao iniciar nem pela rota,
# a não ser que PERMITIR_DADOS_TESTE=1.
# ANTES DE PUBLICAR: apagar este arquivo e o bloco "DADOS DE TESTE" do main.py. Nada mais depende dele.

import os
from datetime import date, datetime, time, timedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from .. import models
from ..database import get_db, SessionLocal
from ..auth import exige_perfil, gerar_hash_senha

router = APIRouter()
TAG_TESTE = ["Dados de teste"]

def _banco_protegido() -> bool:
    # DB_USER definido = MySQL (o banco "de verdade"): só libera com PERMITIR_DADOS_TESTE=1.
    return bool(os.getenv("DB_USER")) and os.getenv("PERMITIR_DADOS_TESTE") != "1"


# ---------------------------------------------------------------------------------------------
# Dados. Cada item foi pensado para exercitar uma parte diferente do front end.
# O último valor de cada linha é a imagem: troque pelo caminho da imagem de cada item.
# ---------------------------------------------------------------------------------------------

IMG = "/rsc/imagens/"                 # arquivos que já existem em client/rsc/imagens
AVATAR = "/rsc/icones/avatar.png"

# (nome, tipo, regiao, imagem)
PARCEIROS = [
    ("USP", "instituição de ensino", "Sudeste", IMG + "comunidade.png"),
    ("UFMG", "instituição de ensino", "Sudeste", IMG + "carreiras.png"),
    ("SENAI Bahia", "instituição de ensino", "Nordeste", IMG + "desenvolvimento.png"),
    ("UFRGS", "instituição de ensino", "Sul", IMG + "beneficios.png"),
    ("Instituto Reconstruir", "ong", "Centro-Oeste", IMG + "home.png"),
    ("TechBridge Brasil", "empresa", "Norte", IMG + "eventos.png"),
]


def _inicio_semestre(dia: date, deslocamento: int = 0) -> date:
    """Primeiro dia do semestre de `dia` (1º: jan-jun, 2º: jul-dez), deslocado por `deslocamento` semestres."""
    meses = dia.year * 12 + (0 if dia.month <= 6 else 6) + 6 * deslocamento
    return date(meses // 12, meses % 12 + 1, 1)


def eventos_de_teste(hoje: date):
    """Datas relativas a hoje: passados e futuros, em vários semestres."""
    def d(dias):
        return hoje + timedelta(days=dias)

    def sem(deslocamento, dias):   # `dias` depois do início do semestre (deslocamento 1 = o próximo)
        return _inicio_semestre(hoje, deslocamento) + timedelta(days=dias)

    # (nome, data, local, regiao, vagas, status, responsavel, parceiro, imagem)
    return [
        # --- realizados (aba Novidades; indicador "realizados"; leads abaixo ficam nestes) ---
        # os dois primeiros caem no semestre anterior; os outros, perto de hoje
        ("Feira de Carreiras USP", sem(-1, 60), "Campus Butantã, São Paulo", "Sudeste", 15, "realizado", "Marina Costa", "USP", IMG + "eventos.png"),
        ("Hackathon UFMG", sem(-1, 130), "Belo Horizonte", "Sudeste", 8, "realizado", "Rodrigo Nunes", "UFMG", IMG + "carreiras.png"),
        ("Semana de Tecnologia SENAI", d(-40), "Salvador", "Nordeste", 10, "realizado", "Marina Costa", "SENAI Bahia", IMG + "desenvolvimento.png"),
        ("Palestra Mulheres na Tecnologia", d(-12), "Porto Alegre", "Sul", 0, "realizado", "Paula Mendes", "UFRGS", IMG + "comunidade.png"),   # 0 vagas: card sem "vagas"
        ("Mutirão de Currículos", d(-5), "Goiânia", "Centro-Oeste", 1, "realizado", "Rodrigo Nunes", "Instituto Reconstruir", IMG + "beneficios.png"),  # 1 vaga: singular

        # --- planejados (Home, Carreiras, aba Eventos, gráfico por mês): 4 semestres diferentes ---
        ("Feira de Estágios UFRGS", d(10), "Porto Alegre", "Sul", 20, "planejado", "Paula Mendes", "UFRGS", IMG + "home.png"),
        ("Workshop de Dados", d(25), "São Paulo", "Sudeste", 12, "planejado", "Marina Costa", "USP", IMG + "desenvolvimento.png"),
        ("Open Day Mercado Livre", sem(1, 20), "Osasco", "Sudeste", 30, "planejado", "Rodrigo Nunes", None, IMG + "eventos.png"),   # sem parceiro
        ("Encontro de Talentos do Norte", sem(1, 75), "Manaus", "Norte", 6, "planejado", "Paula Mendes", "TechBridge Brasil", IMG + "comunidade.png"),
        ("Jornada de Carreira SENAI", sem(2, 30), "Salvador", "Nordeste", 14, "planejado", "Marina Costa", "SENAI Bahia", IMG + "carreiras.png"),
        ("Meetup de Engenharia", sem(2, 100), "Belo Horizonte", "Sudeste", 9, "planejado", "Rodrigo Nunes", "UFMG", IMG + "beneficios.png"),
        ("Feira Virtual de Vagas", sem(3, 45), "Online", None, 25, "planejado", "Paula Mendes", None, None),   # sem região, sem parceiro e sem imagem

        # --- casos de borda ---
        # cancelado: não aparece em Carreiras/Home, não entra na cobertura nem na contagem do parceiro
        ("Roadshow Regional", d(20), "Curitiba", "Sul", 10, "cancelado", "Paula Mendes", "UFRGS", IMG + "home.png"),
        # planejado com data já passada: aparece em Carreiras, mas a Home ignora (só mostra de hoje em diante)
        ("Evento Reagendado", d(-3), "Recife", "Nordeste", 5, "planejado", "Marina Costa", "SENAI Bahia", IMG + "eventos.png"),
    ]


# (nome, email, evento, imagem). Só TA e TAOps enxergam os leads (GET /leads).
LEADS = [
    ("Ana Beatriz Lima", "ana.lima@exemplo.com", "Feira de Carreiras USP", AVATAR),
    ("Carlos Eduardo Souza", "carlos.souza@exemplo.com", "Feira de Carreiras USP", AVATAR),
    ("Juliana Pereira", None, "Feira de Carreiras USP", AVATAR),   # sem e-mail
    ("Rafael Martins", "rafael.martins@exemplo.com", "Hackathon UFMG", AVATAR),
    ("Fernanda Oliveira", "fernanda.o@exemplo.com", "Hackathon UFMG", None),   # sem imagem
    ("Paulo Henrique Alves", None, "Semana de Tecnologia SENAI", AVATAR),
    ("Larissa Gomes", "larissa.gomes@exemplo.com", "Semana de Tecnologia SENAI", AVATAR),
    ("Thiago Ribeiro", "thiago.r@exemplo.com", "Palestra Mulheres na Tecnologia", AVATAR),
    ("Camila Duarte", "camila.duarte@exemplo.com", "Mutirão de Currículos", AVATAR),
]

# (titulo, autor, time, imagem): aba Histórias da Comunidade
HISTORIAS = [
    ("Minha jornada no MELI", "Ana Souza", "Time de Operações", "rsc/eventos/outros (6).jpg"),
    ("Diversidade em ação", "Cucab Ferreira", "Produto", "rsc/eventos/feira_virtual.jpg"),
    ("Do estágio à liderança", "Camila Rodrigues", "Marketing", "rsc/eventos/outros (3).jpg"),
]

FINALIDADE_LEADS = "Contato sobre vagas e eventos do Mercado Livre"

# (titulo, modulos, tempo_conclusao em minutos, imagem)
CURSOS = [
    ("Trilha de Liderança", 14, 420, IMG + "desenvolvimento.png"),
    ("Liderança e Gestão de Pessoas", 8, 120, IMG + "carreiras.png"),
    ("Comunicação Eficaz", 6, 90, IMG + "comunidade.png"),
    ("Excel para Análise de Dados", 10, 300, IMG + "home.png"),
    ("Feedback na Prática", 4, 45, None),   # sem imagem
]


# (titulo, area, local, regiao, modalidade, status, publicada ha quantos dias)
VAGAS = [
    ("Analista de Dados Jr", "Dados", "Osasco", "Sudeste", "híbrido", "aberta", 3),
    ("Engenheiro de Software Pleno", "Tecnologia", "São Paulo", "Sudeste", "remoto", "aberta", 6),
    ("Analista de Operações", "Operações", "Salvador", "Nordeste", "presencial", "aberta", 9),
    ("Especialista de Marketing", "Marketing", "Porto Alegre", "Sul", "híbrido", "aberta", 14),
    ("Analista de Atração de Talentos", "Pessoas", "Osasco", "Sudeste", "híbrido", "aberta", 18),
    ("Product Designer", "Produto", "Online", None, "remoto", "aberta", 21),
    ("Analista Logístico", "Operações", "Goiânia", "Centro-Oeste", "presencial", "aberta", 30),
    ("Cientista de Dados Sr", "Dados", "Belo Horizonte", "Sudeste", "híbrido", "encerrada", 60),
    ("Estágio em Tecnologia", "Tecnologia", "Manaus", "Norte", "presencial", "aberta", 2),
]


def progresso_de_teste(hoje: date):
    """Por conta (e-mail): (curso, modulos_concluidos, ultimo_acesso). Cada conta testa uma situação diferente."""
    def d(dias):
        return hoje + timedelta(days=dias)

    return {
        # user: dois em andamento, dois concluídos
        "user@exemplo.com": [("Trilha de Liderança", 10, d(-4)), ("Comunicação Eficaz", 2, d(-11)),
                 ("Excel para Análise de Dados", 10, d(-24)), ("Feedback na Prática", 4, d(-40))],
        # admin: um concluído, um em andamento
        "admin@exemplo.com": [("Trilha de Liderança", 14, d(-2)), ("Liderança e Gestão de Pessoas", 3, d(-6))],
    }


# (nome, email, senha, perfil, cargo, imagem, eventos_atendidos, vagas_candidatadas): contas para entrar no site
CONTAS = [
    ("Marina Costa", "admin@exemplo.com", "admin123", "admin", "Coordenadora de Talent Attraction", AVATAR, 12, 0),   # 0 vagas: mostra "0"
    ("Ana Beatriz Lima", "user@exemplo.com", "user123", "user", "Analista de Atração de Talentos Jr", AVATAR, 6, 3),
]


# ---------------------------------------------------------------------------------------------
# Gravação (usada ao iniciar e pela rota)
# ---------------------------------------------------------------------------------------------

def _preencher_imagem(registro, imagem, resumo):
    """Item que já existia sem imagem recebe a do exemplo. Nunca sobrescreve uma imagem já preenchida."""
    if imagem and not registro.imagem:
        registro.imagem = imagem
        resumo["imagens_preenchidas"] += 1


def popular_banco(db: Session, limpar: bool = False) -> dict:
    """Grava os dados de teste e devolve um resumo do que foi criado.

    Com o que está em PARCEIROS, eventos_de_teste() e LEADS, o front end deve mostrar
    (GET /dashboard/indicadores): 14 eventos, 5 realizados, 7 parceiros, 9 leads.
    Cobertura por região, sem os cancelados (GET /dashboard/cobertura):
    Sudeste 5, Nordeste 3, Sul 2, Centro-Oeste 1, Norte 1, "sem região" 1.
    Eventos por status: 8 planejados, 5 realizados, 1 cancelado.
    """
    resumo = {"apagados": None, "imagens_preenchidas": 0,
              "parceiros": {"criados": 0, "ja_existiam": 0},
              "eventos": {"criados": 0, "ja_existiam": 0},
              "leads": {"criados": 0, "ja_existiam": 0},
              "cursos": {"criados": 0, "ja_existiam": 0},
              "vagas": {"criados": 0, "ja_existiam": 0},
              "progresso": {"criados": 0, "ja_existiam": 0},
              "historias": {"criados": 0, "ja_existiam": 0},
              "contas": {"criados": 0, "ja_existiam": 0}}

    if limpar:
        # ordem importa: leads dependem de eventos, e eventos de parceiros
        resumo["apagados"] = {"leads": db.query(models.Lead).delete(),
                              "eventos": db.query(models.Evento).delete(),
                              "parceiros": db.query(models.Parceiro).delete(),
                              "progresso": db.query(models.ProgressoCurso).delete(),
                              "cursos": db.query(models.Curso).delete(),
                              "vagas": db.query(models.Vaga).delete(),
                              "historias": db.query(models.Historia).filter(
                                  models.Historia.titulo.in_([h[0] for h in HISTORIAS])).delete(synchronize_session=False),
                              # só as contas de teste: contas reais não são apagadas
                              "contas": db.query(models.Usuario).filter(
                                  models.Usuario.email.in_([c[1] for c in CONTAS])).delete(synchronize_session=False)}

    # a sessão não envia sozinha (autoflush desligado): flush() é o que gera os ids usados abaixo
    parceiros = {}
    for nome, tipo, regiao, imagem in PARCEIROS:
        parceiro = db.query(models.Parceiro).filter_by(nome=nome).first()
        if parceiro:
            resumo["parceiros"]["ja_existiam"] += 1
            _preencher_imagem(parceiro, imagem, resumo)
        else:
            parceiro = models.Parceiro(nome=nome, tipo=tipo, regiao=regiao, imagem=imagem)
            db.add(parceiro)
            db.flush()
            resumo["parceiros"]["criados"] += 1
        parceiros[nome] = parceiro

    eventos = {}
    for nome, data, local, regiao, vagas, status, responsavel, nome_parceiro, imagem in eventos_de_teste(date.today()):
        evento = db.query(models.Evento).filter_by(nome=nome).first()   # o nome identifica o evento de teste
        if evento:
            resumo["eventos"]["ja_existiam"] += 1
            _preencher_imagem(evento, imagem, resumo)
        else:
            parceiro = parceiros.get(nome_parceiro)
            evento = models.Evento(nome=nome, data=data, local=local, regiao=regiao, vagas=vagas,
                                   status=status, responsavel=responsavel, imagem=imagem,
                                   parceiro_id=parceiro.id if parceiro else None)
            db.add(evento)
            db.flush()
            resumo["eventos"]["criados"] += 1
        eventos[nome] = evento

    for nome, email, nome_evento, imagem in LEADS:
        evento = eventos[nome_evento]
        lead = db.query(models.Lead).filter_by(nome=nome, evento_id=evento.id).first()
        consentido_em = datetime.combine(evento.data, time(10, 0))   # no dia do evento
        if lead:
            resumo["leads"]["ja_existiam"] += 1
            _preencher_imagem(lead, imagem, resumo)
            if lead.data_consentimento is None and lead.anonimizado_em is None:   # bancos de versões antigas
                lead.consentimento, lead.data_consentimento = True, consentido_em
                lead.finalidade = FINALIDADE_LEADS
        else:
            db.add(models.Lead(nome=nome, email=email, evento_id=evento.id, imagem=imagem, consentimento=True,
                               data_consentimento=consentido_em, finalidade=FINALIDADE_LEADS))
            db.flush()
            resumo["leads"]["criados"] += 1

    # cursos, vagas, contas de login e progresso de cada conta
    cursos = {}
    for titulo, modulos, tempo, imagem in CURSOS:
        curso = db.query(models.Curso).filter_by(titulo=titulo).first()
        if curso:
            resumo["cursos"]["ja_existiam"] += 1
            _preencher_imagem(curso, imagem, resumo)
        else:
            curso = models.Curso(titulo=titulo, modulos=modulos, tempo_conclusao=tempo, imagem=imagem)
            db.add(curso)
            db.flush()
            resumo["cursos"]["criados"] += 1
        cursos[titulo] = curso

    for titulo, area, local, regiao, modalidade, status, dias in VAGAS:
        if db.query(models.Vaga).filter_by(titulo=titulo).first():
            resumo["vagas"]["ja_existiam"] += 1
        else:
            db.add(models.Vaga(titulo=titulo, area=area, local=local, regiao=regiao, modalidade=modalidade,
                               status=status, data_publicacao=date.today() - timedelta(days=dias)))
            db.flush()
            resumo["vagas"]["criados"] += 1

    for titulo, autor, time_, imagem in HISTORIAS:
        if db.query(models.Historia).filter_by(titulo=titulo).first():
            resumo["historias"]["ja_existiam"] += 1
        else:
            db.add(models.Historia(titulo=titulo, autor=autor, time=time_, imagem=imagem))
            db.flush()
            resumo["historias"]["criados"] += 1

    contas = {}
    for nome, email, senha, perfil, cargo, imagem, eventos_atendidos, vagas_candidatadas in CONTAS:
        conta = db.query(models.Usuario).filter_by(email=email).first()
        if conta:
            resumo["contas"]["ja_existiam"] += 1
            _preencher_imagem(conta, imagem, resumo)
            # contas de versões antigas não tinham cargo nem indicadores
            conta.cargo = conta.cargo or cargo
            if conta.eventos_atendidos is None:
                conta.eventos_atendidos = eventos_atendidos
            if conta.vagas_candidatadas is None:
                conta.vagas_candidatadas = vagas_candidatadas
        else:
            conta = models.Usuario(nome=nome, email=email, senha_hash=gerar_hash_senha(senha), perfil=perfil,
                                   cargo=cargo, imagem=imagem, eventos_atendidos=eventos_atendidos,
                                   vagas_candidatadas=vagas_candidatadas)
            db.add(conta)
            db.flush()
            resumo["contas"]["criados"] += 1
        contas[email] = conta

    for email, linhas in progresso_de_teste(date.today()).items():
        for titulo, concluidos, ultimo in linhas:
            usuario_id, curso_id = contas[email].id, cursos[titulo].id
            if db.query(models.ProgressoCurso).filter_by(usuario_id=usuario_id, curso_id=curso_id).first():
                resumo["progresso"]["ja_existiam"] += 1
            else:
                db.add(models.ProgressoCurso(usuario_id=usuario_id, curso_id=curso_id,
                                             modulos_concluidos=concluidos, ultimo_acesso=ultimo))
                db.flush()
                resumo["progresso"]["criados"] += 1

    db.commit()
    return resumo


# ---------------------------------------------------------------------------------------------
# Ao iniciar o servidor (chamado pelo bloco "DADOS DE TESTE" do main.py)
# ---------------------------------------------------------------------------------------------

def popular_ao_iniciar():
    """Grava o que falta, sem apagar nada. Nunca levanta erro: se falhar, só avisa no terminal."""
    if os.getenv("DADOS_TESTE") == "0":
        print("Dados de teste: gravação automática desligada (DADOS_TESTE=0).")
        return
    if _banco_protegido():
        print("Dados de teste: não gravados (banco MySQL). Defina PERMITIR_DADOS_TESTE=1 para liberar.")
        return

    db = SessionLocal()
    try:
        r = popular_banco(db)
        criados = {tabela: r[tabela]["criados"] for tabela in
                   ("parceiros", "eventos", "leads", "cursos", "vagas", "progresso", "historias", "contas")}
        if any(criados.values()):
            print(f"Dados de teste gravados: {criados['parceiros']} parceiros, {criados['eventos']} eventos, "
                  f"{criados['leads']} leads, {criados['cursos']} cursos, {criados['vagas']} vagas, "
                  f"{criados['progresso']} registros de progresso, {criados['historias']} histórias, "
                  f"{criados['contas']} contas de login.")
        else:
            print("Dados de teste: já estavam no banco.")
        print("Contas de teste: admin@exemplo.com / admin123 (admin) e user@exemplo.com / user123 (user).")
        if r["imagens_preenchidas"]:
            print(f"Dados de teste: {r['imagens_preenchidas']} imagens preenchidas em itens que estavam sem imagem.")
    except Exception as erro:   # o servidor sobe mesmo assim
        db.rollback()
        print(f"Dados de teste: não foi possível gravar ({erro}).")
    finally:
        db.close()


# ---------------------------------------------------------------------------------------------
# A rota (para refazer na mão, inclusive apagando tudo antes)
# ---------------------------------------------------------------------------------------------

@router.post("/dados-teste", tags=TAG_TESTE)
@router.post("/dados-teste/", include_in_schema=False)
def popular(limpar: bool = False, db: Session = Depends(get_db),
            _=Depends(exige_perfil("admin"))):
    """Grava os dados de teste (ver popular_banco). Com ?limpar=true apaga tudo o que é de teste antes."""
    if _banco_protegido():
        raise HTTPException(403, "Dados de teste desligados para MySQL. "
                                 "Defina PERMITIR_DADOS_TESTE=1 se tiver certeza.")
    return popular_banco(db, limpar)
<<<<<<< HEAD


# ---------------------------------------------------------------------------------------------
# Rotas de leitura que o front end usa nas páginas Desenvolvimento e Perfil
# ---------------------------------------------------------------------------------------------

@router.get("/cursos", tags=TAG_LEITURA)
def listar_cursos(db: Session = Depends(get_db), _=Depends(perfil_atual)):
    """Lista de cursos (global.js -> cursos.comProgresso)."""
    return [{"id": c.id, "titulo": c.titulo, "modulos": c.modulos,
             "tempo_conclusao": c.tempo_conclusao, "imagem": c.imagem}
            for c in db.query(TCurso).order_by(TCurso.id).all()]


@router.post("/cursos", response_model=schemas.CursoOut, status_code=201, tags=TAG_LEITURA)
def criar_curso(dados: schemas.CursoIn, db: Session = Depends(get_db), _=Depends(exige_perfil("admin"))):
    """Cadastra um curso (página Administrativo). Ele aparece na página Desenvolvimento no próximo carregamento."""
    if db.query(TCurso).filter_by(titulo=dados.titulo).first():
        raise HTTPException(409, "Curso já cadastrado")
    curso = TCurso(**dados.model_dump())
    db.add(curso)
    db.commit()
    db.refresh(curso)
    return curso


@router.get("/cursos/progresso", tags=TAG_LEITURA)
def progresso_dos_cursos(db: Session = Depends(get_db), perfil: str = Depends(perfil_atual)):
    """Quanto o perfil do header já fez de cada curso (global.js -> cursos.comProgresso)."""
    linhas = db.query(TProgressoCurso).filter_by(perfil=perfil).order_by(TProgressoCurso.curso_id).all()
    return [{"curso_id": l.curso_id, "modulos_concluidos": l.modulos_concluidos,
             "ultimo_acesso": l.ultimo_acesso.isoformat() if l.ultimo_acesso else None}
            for l in linhas]


@router.get("/perfil", tags=TAG_LEITURA)
def meu_perfil(db: Session = Depends(get_db), perfil: str = Depends(perfil_atual)):
    """Dados do perfil do header (perfil.js -> hooks nome, emprego, imagem e indicadores)."""
    usuario = db.get(TUsuario, perfil)
    if not usuario:
        raise HTTPException(404, "Perfil sem dados")
    return {"nome": usuario.nome, "emprego": usuario.emprego, "imagem": usuario.imagem,
            "eventos_atendidos": usuario.eventos_atendidos,
            "vagas_candidatadas": usuario.vagas_candidatadas}


@router.patch("/cursos/{curso_id}", tags=TAG_LEITURA)
def editar_curso(curso_id: int, dados: schemas.CursoPatch, db: Session = Depends(get_db),
                 _=Depends(exige_perfil("admin"))):
    """Edita um curso (página Administrativo). Só os campos enviados mudam."""
    curso = db.get(TCurso, curso_id)
    if not curso:
        raise HTTPException(404, "Curso não encontrado")
    campos = dados.model_dump(exclude_unset=True)
    novo_titulo = campos.get("titulo")
    if novo_titulo and db.query(TCurso).filter(TCurso.titulo == novo_titulo, TCurso.id != curso_id).first():
        raise HTTPException(409, "Curso já cadastrado")
    for campo, valor in campos.items():
        setattr(curso, campo, valor)
    db.commit()
    db.refresh(curso)
    return {"id": curso.id, "titulo": curso.titulo, "modulos": curso.modulos,
            "tempo_conclusao": curso.tempo_conclusao, "imagem": curso.imagem}


@router.patch("/perfil", tags=TAG_LEITURA)
def editar_perfil(dados: schemas.PerfilPatch, db: Session = Depends(get_db),
                  perfil: str = Depends(perfil_atual)):
    """Edita nome e foto do perfil do header (botão "Editar perfil" da página Perfil)."""
    usuario = db.get(TUsuario, perfil)
    if not usuario:
        raise HTTPException(404, "Perfil sem dados")
    campos = dados.model_dump(exclude_unset=True)
    for campo, valor in campos.items():
        setattr(usuario, campo, valor)

    # mantém a conta de login igual (senão o nome/foto antigos voltam ao entrar de novo);
    # só mexe quando há uma única conta com esse perfil, para não trocar a de outra pessoa
    contas = db.query(models.Usuario).filter_by(perfil=perfil).all()
    if len(contas) == 1:
        for campo in ("nome", "imagem"):
            if campo in campos:
                setattr(contas[0], campo, campos[campo])

    db.commit()
    db.refresh(usuario)
    return {"nome": usuario.nome, "emprego": usuario.emprego, "imagem": usuario.imagem,
            "eventos_atendidos": usuario.eventos_atendidos,
            "vagas_candidatadas": usuario.vagas_candidatadas}
=======
>>>>>>> 72e16eb5870e88f0712b204a423b528a82f4368d
