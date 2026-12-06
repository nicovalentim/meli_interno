# Portal Talent Attraction – Backend

API em FastAPI com eventos, parceiros e leads, controle de acesso por perfil e indicadores para dashboards.

> **Versão de demonstração.** O perfil de acesso vai no header `X-Perfil`, que qualquer pessoa pode forjar. Não use com dados reais.

![Visão geral do portal](_readme/geral.gif)

## Funcionalidades

- Login com dois perfis: **admin** (vê e edita tudo) e **user** (só consulta).
- **Home** com os próximos eventos em destaque.
- **Carreiras** com busca e filtros por localização, parceiro e mês.
- **Comunidade** com histórias, eventos, parceiros e novidades.
- **Desenvolvimento** com cursos e acompanhamento de progresso.
- **Perfil** com edição de nome, cargo e foto, e indicadores pessoais.
- **Administrativo** com indicadores, gráficos e lista de usuários (só admin).
- Cadastro e edição de eventos, vagas e cursos nas próprias páginas, só para admin.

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

Abra http://127.0.0.1:8000 (API em `/docs`). Na primeira execução o banco `server/meli_ta.db` é criado e preenchido com dados de teste, sem duplicar nas próximas. Use `DADOS_TESTE=0` para desligar isso e `PORT` para trocar a porta.

| Perfil | E-mail | Senha |
|---|---|---|
| Administrador | `admin@exemplo.com` | `admin123` |
| Usuário | `user@exemplo.com` | `user123` |

## Área do administrador

No topo de algumas páginas o admin vê um painel recolhido atrás de uma seta, com busca, botão **+** para cadastrar e **Editar** em cada linha: eventos (Home e Comunidade), vagas (Carreiras) e cursos (Desenvolvimento).

![Cadastro e edição pelo admin](_readme/admin.gif)

## Trocando imagens

- **Eventos, vagas, cursos, parceiros e perfil:** edite o item e preencha **Imagem** com um link ou com o caminho de um arquivo em `client/rsc`, por exemplo `rsc/eventos/feira_virtual.jpg`. Vazio ou link quebrado usa a imagem padrão.
- **Histórias da Comunidade:** preencha o campo `imagem` de cada história na lista em `client/js/comunidade.js`.

## API

Perfil enviado em `X-Perfil` (o front faz isso após o login). Listagens aceitam `limit` e `offset`.

| Rota | Acesso |
|---|---|
| `POST /login` | todos |
| `GET /eventos`, `/parceiros`, `/vagas`, `/cursos`, `/perfil` | admin e user |
| `POST` em `/eventos`, `/parceiros`, `/vagas`, `/cursos`; `PUT`, `PATCH` e `DELETE /eventos/{id}` | admin |
| `/leads`, `/usuarios`, `/dashboard/*` | admin |

## MySQL (opcional)

Rode `server/banco.sql` no MySQL e defina `DB_USER`, `DB_PASSWORD` (e, se precisar, `DB_HOST`, `DB_PORT`, `DB_NAME`) antes de `python app.py`. Sem `DB_USER` o projeto usa SQLite. Com MySQL os dados de teste só são gravados com `PERMITIR_DADOS_TESTE=1`.

## Estrutura

```
meli_interno/
├── app.py          # sobe o servidor (API + front end)
├── client/         # html/, css/ e js/ (um arquivo de cada por página + globais), rsc/
└── server/app/     # main, models, schemas, auth, database e routers/
```

Cada página tem `html`, `css` e `js` com o mesmo nome (`perfil.html`, `perfil.css`, `perfil.js`), e só os arquivos globais (`global.css`, `global.js`, `carregar.js`) e o `template.html` são compartilhados. Variáveis em `camelCase`.

## Pendências

- Login real (JWT ou SSO) no lugar do `X-Perfil`.
- Rota para editar vagas, upload de imagens e histórias da Comunidade no servidor.
- LGPD nos leads, migrações (Alembic) e testes automatizados.
- Remover os dados de teste (`dados_teste.py` e o bloco no `main.py`) antes de publicar.
