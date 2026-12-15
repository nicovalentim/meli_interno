# Portal Talent Attraction – Backend

API em FastAPI com eventos, parceiros e leads, login com JWT, controle de acesso por perfil e indicadores para dashboards.

> **Antes de publicar:** defina `JWT_SEGREDO`, remova os dados de teste (veja Pendências) e troque as senhas das contas de exemplo.

![Visão geral do portal](_readme/geral.gif)

## Funcionalidades

- Login com token JWT e dois perfis: **admin** (vê e edita tudo) e **user** (só consulta).
- **Home** com os próximos eventos em destaque.
- **Carreiras** com busca e filtros por localização, parceiro e mês.
- **Comunidade** com histórias, eventos, parceiros e novidades.
- **Desenvolvimento** com cursos e acompanhamento de progresso.
<<<<<<< HEAD
- **Perfil** com edição de nome e foto, e indicadores pessoais.
=======
- **Perfil** com edição de nome e cargo, envio de foto e indicadores pessoais.
>>>>>>> 72e16eb5870e88f0712b204a423b528a82f4368d
- **Administrativo** com indicadores, gráficos e lista de usuários (só admin).
- Cadastro e edição de eventos, vagas, cursos e histórias nas próprias páginas, só para admin, com envio de imagens.
- Leads com consentimento, anonimização e prazo de retenção (LGPD).

![Login e logout](_readme/login.gif)

![Filtros em Carreiras](_readme/filtros.gif)

## Como rodar

Requer Python 3.10 ou mais novo.

```bash
git clone https://github.com/nicovalentim/meli_interno.git
cd meli_interno
pip install -r server/requirements.txt
python app.py
```

Abra http://127.0.0.1:8000 (API em `/docs`; para testar lá, faça `POST /login` e cole o `token` em **Authorize**). Na primeira execução o banco `server/meli_ta.db` é criado pelas migrações e preenchido com dados de teste, sem duplicar nas próximas. Um banco de versão anterior é atualizado sozinho ao iniciar.

| Variável | Para quê |
|---|---|
| `JWT_SEGREDO` | Chave que assina os tokens (32+ caracteres). Sem ela, uma é gerada e guardada em `server/.segredo_jwt`. **Obrigatória em produção.** |
| `JWT_HORAS` | Validade do login, em horas (padrão 8). |
| `LEADS_RETENCAO_DIAS` | Depois de quantos dias os leads são anonimizados (padrão 730). |
| `DADOS_TESTE=0` | Não grava os dados de teste. |
| `PORT` | Porta do servidor (padrão 8000). |

| Perfil | E-mail | Senha |
|---|---|---|
| Administrador | `admin@exemplo.com` | `admin123` |
| Usuário | `user@exemplo.com` | `user123` |

## Área do administrador

No topo de algumas páginas o admin vê um painel recolhido atrás de uma seta, com busca, botão **+** para cadastrar e **Editar** em cada linha: eventos (Home e Comunidade), histórias (Comunidade), vagas (Carreiras) e cursos (Desenvolvimento).

![Cadastro e edição pelo admin](_readme/admin.gif)

## Trocando imagens

- **Eventos, cursos e histórias:** no formulário de edição, use **Enviar arquivo** no campo **Imagem** (PNG, JPG ou WEBP; reduzida para no máximo 1600 px e salva em `client/rsc/uploads`) ou preencha um link ou caminho em `client/rsc`, por exemplo `rsc/eventos/feira_virtual.jpg`. Vazio ou link quebrado usa a imagem padrão. Parceiros recebem imagem pela API (`PATCH /parceiros/{id}`).
- **Foto de perfil:** em Perfil, use **Trocar foto** para enviar um arquivo (recortado e reduzido para 256×256 e guardado no banco) ou **Editar perfil** para usar um link.

## API

`POST /login` devolve um `token`; as outras rotas pedem o header `Authorization: Bearer <token>` (o front faz isso sozinho). O perfil é lido do banco a cada requisição. Listagens aceitam `limit` e `offset`.

| Rota | Acesso |
|---|---|
| `POST /login` | todos |
<<<<<<< HEAD
| `GET /eventos`, `/parceiros`, `/vagas`, `/cursos`, `/perfil` | admin e user |
| `POST` em `/eventos`, `/parceiros`, `/vagas`, `/cursos`; `PUT`, `PATCH` e `DELETE /eventos/{id}`; `PATCH /vagas/{id}` e `/cursos/{id}` | admin |
| `PATCH /perfil` (nome e foto de quem está logado) | admin e user |
| `/leads`, `/usuarios`, `/dashboard/*` | admin |
=======
| `GET /eventos`, `/parceiros`, `/vagas`, `/cursos`, `/historias` | admin e user |
| `GET /cursos/progresso`, `GET` e `PATCH /perfil`, `PUT /perfil/imagem` (do usuário logado) | admin e user |
| `GET /usuarios/{id}/imagem` (foto enviada; sem token, para funcionar em `<img>`) | todos |
| `POST` em `/eventos`, `/parceiros`, `/vagas`, `/cursos`, `/historias`; `PATCH` em `/eventos/{id}`, `/parceiros/{id}`, `/vagas/{id}`, `/cursos/{id}`, `/historias/{id}`; `PUT /eventos/{id}`; `DELETE` em `/eventos/{id}` e `/historias/{id}` | admin |
| `POST /uploads/imagens` (imagem em base64; devolve o caminho para o campo `imagem`) | admin |
| `/leads`, `GET /usuarios`, `/dashboard/*` | admin |

## LGPD nos leads

- `POST /leads` só aceita com `"consentimento": true`; o servidor guarda quando foi dado (`data_consentimento`) e a `finalidade`.
- `GET /leads/{id}` mostra tudo o que o portal guarda sobre a pessoa (pedido de acesso).
- `POST /leads/{id}/anonimizar` apaga nome, e-mail e foto e mantém o lead nas contagens; `DELETE /leads/{id}` apaga de vez.
- Leads com consentimento (ou, sem ele, evento) mais antigo que `LEADS_RETENCAO_DIAS` são anonimizados ao iniciar o servidor e por `POST /leads/retencao`.

## Banco e migrações

As tabelas são criadas e atualizadas pelo **Alembic** (`server/alembic/versions`), sozinho ao iniciar o servidor. Bancos de antes do Alembic são ajustados e marcados como versão `0001` automaticamente. Depois de mudar `server/app/models.py`, gere uma migração na raiz do projeto:

```bash
alembic -c server/alembic.ini revision --autogenerate -m "o que mudou"
```

Revise o arquivo gerado; ele é aplicado no próximo `python app.py` (ou com `alembic -c server/alembic.ini upgrade head`).

## Testes

```bash
pip install -r server/requirements.txt -r server/requirements-dev.txt
pytest
```

Os testes usam um banco e uma pasta de uploads temporários, sem tocar em `server/meli_ta.db`.
>>>>>>> 72e16eb5870e88f0712b204a423b528a82f4368d

## MySQL (opcional)

Rode `server/banco.sql` no MySQL e defina `DB_USER`, `DB_PASSWORD` (e, se precisar, `DB_HOST`, `DB_PORT`, `DB_NAME`) antes de `python app.py`. Sem `DB_USER` o projeto usa SQLite. Com MySQL os dados de teste só são gravados com `PERMITIR_DADOS_TESTE=1`. Um banco MySQL de antes do Alembic não é alterado sozinho: o terminal mostra os `ALTER TABLE` para rodar antes.

## Estrutura

```
meli_interno/
├── app.py          # sobe o servidor (API + front end)
├── pytest.ini
├── client/         # html/, css/ e js/ (um arquivo de cada por página + globais), rsc/ (uploads/ fora do git)
└── server/
    ├── app/        # main, models, schemas, auth, database, migracoes e routers/
    ├── alembic/    # migrações do banco
    └── tests/      # testes automatizados (pytest)
```

Cada página tem `html`, `css` e `js` com o mesmo nome (`perfil.html`, `perfil.css`, `perfil.js`), e só os arquivos globais (`global.css`, `global.js`, `carregar.js`) e o `template.html` são compartilhados. Variáveis em `camelCase`.

## Pendências

<<<<<<< HEAD
- Login real (JWT ou SSO) no lugar do `X-Perfil`.
- Upload de imagens e histórias da Comunidade no servidor.
- LGPD nos leads, migrações (Alembic) e testes automatizados.
- Remover os dados de teste (`dados_teste.py` e o bloco no `main.py`) antes de publicar.
=======
- Antes de publicar: remover os dados de teste (`server/app/routers/dados_teste.py` e o bloco marcado no `main.py`; nada mais depende deles), definir `JWT_SEGREDO` e deixar `modoTeste = false` no `global.js`.
- SSO corporativo, se for exigido: hoje o login é por e-mail e senha com JWT.
- LGPD além do técnico: texto de consentimento no ponto de captação dos leads e validação do prazo de retenção com o jurídico.
>>>>>>> 72e16eb5870e88f0712b204a423b528a82f4368d
