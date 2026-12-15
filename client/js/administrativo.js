import { banco, sessao } from "./banco.js";
import { formatar, buscarTodos, escapar, capitalizar, urlImagem } from "./global.js";
import { grafico } from "./grafico.js";
import { rota } from "./rotas.js";

const avatarPadrao = "../rsc/icones/avatar.png";
const tamanhoMaximoRotulo = 16;

function abreviar(texto, maximo = tamanhoMaximoRotulo) {
    const valor = String(texto ?? "");
    return valor.length > maximo ? `${valor.slice(0, maximo - 1).trimEnd()}…` : valor;
}

const graficos = {
    fontes() {
        return [...document.querySelectorAll("canvas.grafico")]
            .map(canvas => administrativo.normalizar(canvas.dataset.grafico1));
    },

    montar() {
        let timer;
        window.addEventListener("resize", () => {
            clearTimeout(timer);
            timer = setTimeout(() => this.atualizar(), 100);
        });
    },

    margemInferior(rotulos, rotacao) {
        const maior = Math.max(0, ...rotulos.map(rotulo => rotulo.length));
        const altura = Math.ceil(maior * 7 * Math.sin((Math.abs(rotacao) * Math.PI) / 180)) + 20;
        return Math.max(65, altura);
    },

    atualizar() {
        document.querySelectorAll("canvas.grafico").forEach(canvas => {
            const nomeFonte = administrativo.normalizar(canvas.dataset.grafico1);
            const nomeAgrupamento = administrativo.normalizar(canvas.dataset.grafico2);
            const tipo = administrativo.normalizar(canvas.dataset.tipo) || "rosca";

            const agrupar = administrativo.fontes[nomeFonte]?.agrupamentos[nomeAgrupamento];
            if (!agrupar) {
                console.warn(`Canvas sem dados válidos: data-grafico1="${canvas.dataset.grafico1}" data-grafico2="${canvas.dataset.grafico2}"`, canvas);
                return;
            }

            const lista = administrativo.cache[nomeFonte];
            const dados = lista ? agrupar(lista) : null;
            if (!dados || dados.valores.length === 0) {
                grafico.semDados(canvas);
                return;
            }

            const rotulos = dados.rotulos.map(rotulo => abreviar(rotulo));
            const rotacao = Number(canvas.dataset.rotacao) || 0;

            grafico.desenhar(tipo, dados.valores, rotulos, canvas, {
                rotacionarX: rotacao,
                padding: rotacao !== 0 ? { top: 30, bottom: this.margemInferior(rotulos, rotacao) } : {}
            });
        });
    }
};

const indicadores = {
    itens: [
        { rotulo: "Eventos", fonte: "eventos", valor: (lista) => lista.length },
        {
            rotulo: "Eventos realizados",
            fonte: "eventos",
            valor: (lista) => lista.filter(evento => evento.status === formatar.status("realizado")).length
        },
        { rotulo: "Parceiros", fonte: "parceiros", valor: (lista) => lista.length },
        { rotulo: "Leads", fonte: "leads", valor: (lista) => lista.length },
        { rotulo: "Cursos", fonte: "cursos", valor: (lista) => lista.length },
        {
            rotulo: "Vagas abertas",
            fonte: "vagas",
            valor: (lista) => lista.filter(vaga => vaga.status === "aberta").length
        },
        { rotulo: "Usuários", fonte: "usuarios", valor: (lista) => lista.length }
    ],

    fontes() {
        return this.itens.map(item => item.fonte);
    },

    gerarCard(item, texto) {
        return `
            <article class="indicador">
                <p class="indicadorValor">${escapar(texto)}</p>
                <p class="indicadorRotulo">${escapar(item.rotulo)}</p>
            </article>`;
    },

    pintar(textoDe) {
        const alvo = document.getElementById("indicadores");
        if (alvo) alvo.innerHTML = this.itens.map(item => this.gerarCard(item, textoDe(item))).join("");
    },

    montar() {
        this.pintar(() => "…");
    },

    atualizar() {
        this.pintar(item => {
            const lista = administrativo.cache[item.fonte];
            return lista ? Number(item.valor(lista)).toLocaleString("pt-BR") : "—";
        });
    }
};

const tabelas = {
    definicoes: {
        usuarios: {
            fonte: "usuarios",
            vazio: "Nenhum usuário cadastrado.",
            colunas: [
                { rotulo: "Nome", valor: (usuario) => usuario.nome, imagem: (usuario) => urlImagem(usuario.imagem, avatarPadrao) },
                { rotulo: "E-mail", valor: (usuario) => usuario.email },
                { rotulo: "Perfil", valor: (usuario) => usuario.perfilRotulo }
            ]
        }
    },

    elementos() {
        return [...document.querySelectorAll("[data-tabela]")];
    },

    fontes() {
        return this.elementos()
            .map(elemento => this.definicoes[elemento.dataset.tabela]?.fonte)
            .filter(Boolean);
    },

    montar() {
        this.elementos().forEach(elemento => {
            const definicao = this.definicoes[elemento.dataset.tabela];
            if (!definicao) return;

            const cabecalho = definicao.colunas.map(coluna => `<th scope="col">${escapar(coluna.rotulo)}</th>`).join("");
            elemento.querySelector("thead").innerHTML = `<tr>${cabecalho}</tr>`;
            this.aviso(elemento, "Carregando...");

            elemento.querySelector(".buscaTabela")?.addEventListener("input", () => this.preencher(elemento));
        });
    },

    aviso(elemento, texto) {
        const aviso = elemento.querySelector(".avisoTabela");
        if (!aviso) return;
        aviso.textContent = texto;
        aviso.hidden = !texto;
    },

    gerarCelula(coluna, item) {
        const imagem = coluna.imagem
            ? `<img class="miniaturaTabela" src="${escapar(coluna.imagem(item))}" alt="" />`
            : "";
        return `<td>${imagem}${escapar(coluna.valor(item))}</td>`;
    },

    gerarLinha(definicao, item) {
        return `<tr>${definicao.colunas.map(coluna => this.gerarCelula(coluna, item)).join("")}</tr>`;
    },

    preencher(elemento) {
        const definicao = this.definicoes[elemento.dataset.tabela];
        const lista = administrativo.cache[definicao.fonte];
        const corpo = elemento.querySelector("tbody");
        const contador = elemento.querySelector(".contadorTabela");

        if (!lista) {
            corpo.innerHTML = "";
            if (contador) contador.textContent = "";
            this.aviso(elemento, "Não foi possível carregar os dados agora.");
            return;
        }

        const busca = administrativo.normalizar(elemento.querySelector(".buscaTabela")?.value);
        const visiveis = lista.filter(item =>
            !busca || administrativo.normalizar(definicao.colunas.map(coluna => coluna.valor(item)).join(" ")).includes(busca)
        );

        corpo.innerHTML = visiveis.map(item => this.gerarLinha(definicao, item)).join("");
        if (contador) contador.textContent = lista.length ? `Exibindo ${visiveis.length} de ${lista.length}` : "";

        if (lista.length === 0) this.aviso(elemento, definicao.vazio);
        else if (visiveis.length === 0) this.aviso(elemento, "Nenhum resultado para a busca.");
        else this.aviso(elemento, "");
    },

    atualizar() {
        this.elementos().forEach(elemento => {
            if (this.definicoes[elemento.dataset.tabela]) this.preencher(elemento);
        });
    }
};

export const administrativo = {
    fontes: {
        eventos: {
            async carregar() {
                const [lista, parceiros] = await Promise.all([
                    buscarTodos(rota.eventos),
                    buscarTodos(rota.parceiros).catch(() => [])
                ]);
                const porId = Object.fromEntries(parceiros.map(p => [p.id, p]));

                return lista.map(evento => ({
                    ...evento,
                    status: formatar.status(evento.status || "planejado"),
                    parceiro: porId[evento.parceiroId]?.nome || "Sem parceiro",
                    regiao: evento.regiao || "Sem região",
                    mes: formatar.chaveMes(evento.data)
                }));
            },
            agrupamentos: {
                status: (lista) => administrativo.agruparPor(lista, "status"),
                regiao: (lista) => administrativo.agruparPor(lista, "regiao"),
                parceiro: (lista) => administrativo.agruparPor(lista, "parceiro"),
                mes: (lista) => administrativo.agruparPorMes(lista),
                vagas: (lista) => administrativo.somarPor(lista, "regiao", "vagas")
            }
        },

        cobertura: {
            carregar: () => banco.buscar(rota.cobertura),
            agrupamentos: {
                regiao: (lista) => ({
                    rotulos: lista.map(l => l.regiao),
                    valores: lista.map(l => l.eventos)
                })
            }
        },

        parceiros: {
            carregar: () => buscarTodos(rota.parceiros),
            agrupamentos: {
                tipo: (lista) => administrativo.agruparPor(lista, "tipo"),
                regiao: (lista) => administrativo.agruparPor(lista, "regiao")
            }
        },

        leads: {
            async carregar() {
                const [lista, eventos] = await Promise.all([
                    buscarTodos(rota.leads),
                    buscarTodos(rota.eventos).catch(() => [])
                ]);
                const porId = Object.fromEntries(eventos.map(e => [e.id, e]));

                return lista.map(lead => ({
                    ...lead,
                    evento: porId[lead.eventoId]?.nome || "Sem evento"
                }));
            },
            agrupamentos: {
                evento: (lista) => administrativo.agruparPor(lista, "evento")
            }
        },

        cursos: {
            async carregar() {
                const lista = await buscarTodos(rota.cursos);
                return lista.map(curso => ({
                    ...curso,
                    faixaDuracao: administrativo.faixaDuracao(curso.tempoConclusao)
                }));
            },
            agrupamentos: {
                modulos: (lista) => administrativo.somarPor(lista, "titulo", "modulos"),
                duracao: (lista) => administrativo.agruparPor(lista, "faixaDuracao", administrativo.faixasDuracao)
            }
        },

        vagas: {
            async carregar() {
                const lista = await buscarTodos(rota.vagas);
                return lista.map(vaga => ({
                    ...vaga,
                    area: vaga.area || "Sem área",
                    regiao: vaga.regiao || "Sem região",
                    modalidadeRotulo: capitalizar(vaga.modalidade)
                }));
            },
            agrupamentos: {
                area: (lista) => administrativo.agruparPor(lista.filter(v => v.status === "aberta"), "area"),
                modalidade: (lista) => administrativo.agruparPor(lista.filter(v => v.status === "aberta"), "modalidadeRotulo"),
                regiao: (lista) => administrativo.agruparPor(lista.filter(v => v.status === "aberta"), "regiao")
            }
        },

        usuarios: {
            async carregar() {
                const lista = await buscarTodos(rota.usuarios);
                return lista.map(usuario => ({
                    ...usuario,
                    perfilRotulo: sessao.rotuloPerfil(usuario.perfil)
                }));
            },
            agrupamentos: {
                perfil: (lista) => administrativo.agruparPor(lista, "perfilRotulo")
            }
        }
    },

    cache: {},

    paineis: [graficos, indicadores, tabelas],

    faixasDuracao: ["Até 1h", "De 1h a 3h", "Mais de 3h"],

    faixaDuracao(minutos) {
        const total = Number(minutos) || 0;
        if (total <= 60) return this.faixasDuracao[0];
        if (total <= 180) return this.faixasDuracao[1];
        return this.faixasDuracao[2];
    },

    normalizar(texto) {
        return String(texto ?? "")
            .toLowerCase()
            .normalize("NFD")
            .replace(/[\u0300-\u036f]/g, "")
            .trim();
    },

    async carregarFonte(nome) {
        const fonte = this.fontes[nome];
        if (!fonte) return null;
        if (this.cache[nome]) return this.cache[nome];

        try {
            const lista = await fonte.carregar();
            this.cache[nome] = Array.isArray(lista) ? lista : [];
        } catch (erro) {
            console.error(`Erro ao buscar "${nome}": `, erro);
            this.cache[nome] = null;
        }
        return this.cache[nome];
    },

    agruparPor(lista, campo, ordem = []) {
        const grupos = new Map();

        lista.forEach(item => {
            const valor = String(item[campo] ?? "").trim();
            if (!valor) return;

            const chave = this.normalizar(valor);
            const grupo = grupos.get(chave) || { rotulo: valor, quantidade: 0 };
            grupo.quantidade++;
            grupos.set(chave, grupo);
        });

        const grupo = [...grupos.values()];
        if (ordem.length) grupo.sort((a, b) => ordem.indexOf(a.rotulo) - ordem.indexOf(b.rotulo));
        return { rotulos: grupo.map(g => g.rotulo), valores: grupo.map(g => g.quantidade) };
    },

    somarPor(lista, campoGrupo, campoValor) {
        const grupos = new Map();

        lista.forEach(item => {
            const valor = Number(item[campoValor]);
            const rotulo = String(item[campoGrupo] ?? "").trim();
            if (!rotulo || !(valor > 0)) return;

            const chave = this.normalizar(rotulo);
            const grupo = grupos.get(chave) || { rotulo, soma: 0 };
            grupo.soma += valor;
            grupos.set(chave, grupo);
        });

        const grupo = [...grupos.values()];
        return { rotulos: grupo.map(g => g.rotulo), valores: grupo.map(g => g.soma) };
    },

    agruparPorMes(lista) {
        const contagem = new Map();

        lista.forEach(item => {
            if (!item.mes) return;
            contagem.set(item.mes, (contagem.get(item.mes) || 0) + 1);
        });

        const meses = [...contagem.keys()].sort();
        return {
            rotulos: meses.map(m => formatar.mesCurto(m)),
            valores: meses.map(m => contagem.get(m))
        };
    },

    fontesUsadas() {
        return new Set(this.paineis.flatMap(painel => painel.fontes()));
    },

    async render() {
        grafico.preparar();
        this.paineis.forEach(painel => painel.montar());

        await Promise.all([...this.fontesUsadas()].map(nome => this.carregarFonte(nome)));
        this.paineis.forEach(painel => painel.atualizar());
    },

    async atualizar(afetadas = []) {
        afetadas.forEach(nome => delete this.cache[nome]);
        await Promise.all(afetadas.map(nome => this.carregarFonte(nome)));
        this.paineis.forEach(painel => painel.atualizar());
    }
};

administrativo.render();