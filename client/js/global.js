import { footer, header, nav } from "./carregar.js";
import { banco, sessao, ApiErro } from "./banco.js";
import { rota } from "./rotas.js";

            // TEMPORÁRIO: true = abre todas as páginas sem passar pela tela de login: o site entra sozinho
            // com a conta de teste abaixo (precisa dos dados de teste no banco).
            // Voltar para false antes de publicar (a sessão de teste é apagada sozinha).
            const modoTeste = false;
            const contasModoTeste = {
                admin: { email: "admin@exemplo.com", senha: "admin123" },   // abre tudo
                user: { email: "user@exemplo.com", senha: "user123" }      // simula o usuário comum
            };
            const perfilModoTeste = "admin";
            const marcaModoTeste = "meli:modoTeste";

const meses = ["janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"];

const rotulosStatus = { planejado: "Planejado", realizado: "Realizado", cancelado: "Cancelado" };

export const formatar = {
    data(iso) {
        const [ano, mes, dia] = String(iso ?? "").split("-");
        return ano && mes && dia ? `${dia}/${mes}/${ano}` : "";
    },

    chaveMes(iso) {
        return String(iso ?? "").slice(0, 7);
    },

    mes(chave) {
        const [ano, mes] = String(chave ?? "").split("-");
        const nome = meses[Number(mes) - 1];
        return nome ? `${nome} de ${ano}` : "";
    },

    mesCurto(chave) {
        const [ano, mes] = String(chave ?? "").split("-");
        const nome = meses[Number(mes) - 1];
        return nome ? `${nome.slice(0, 3)}/${ano.slice(2)}` : "";
    },

    duracao(minutos) {
        const total = Math.round(Number(minutos) || 0);
        if (total <= 0) return "";
        const horas = Math.floor(total / 60);
        const resto = total % 60;
        if (horas === 0) return `${resto}min`;
        return resto ? `${horas}h${String(resto).padStart(2, "0")}` : `${horas}h`;
    },

    status(status) {
        return rotulosStatus[status] || status || "";
    },

    hoje() {
        const d = new Date();
        const dois = (n) => String(n).padStart(2, "0");
        return `${d.getFullYear()}-${dois(d.getMonth() + 1)}-${dois(d.getDate())}`;
    }
};

const limiteMaximo = 500;
const maxPaginas = 20;

export async function buscarTodos(caminho, filtros = {}, opcoes = {}) {
    const todos = [];
    for (let pagina = 0; pagina < maxPaginas; pagina++) {
        const lote = await banco.buscar(caminho, {
            params: { ...filtros, limit: limiteMaximo, offset: pagina * limiteMaximo },
            ...opcoes
        });
        todos.push(...lote);
        if (lote.length < limiteMaximo) break;
    }
    return todos;
}

async function listaOuVaziaSeNaoExiste(caminho) {
    try {
        return await banco.buscar(caminho);
    } catch (erro) {
        if (erro instanceof ApiErro && erro.naoEncontrado) {
            console.warn(`Rota ${caminho} ainda não existe no servidor: lista vazia.`);
            return [];
        }
        throw erro;
    }
}

let cursosEmMemoria = null;

export const cursos = {
    comProgresso() {
        cursosEmMemoria ??= (async () => {
            const [lista, progresso] = await Promise.all([
                listaOuVaziaSeNaoExiste(rota.cursos),
                listaOuVaziaSeNaoExiste(rota.cursosProgresso).catch(() => [])
            ]);
            const porCurso = new Map(progresso.map(p => [Number(p.cursoId), p]));

            return lista.map(curso => {
                const modulos = Number(curso.modulos) || 0;
                const feito = porCurso.get(Number(curso.id));
                const concluidos = Math.min(Math.max(Number(feito?.modulosConcluidos) || 0, 0), modulos);

                return {
                    ...curso,
                    modulos,
                    tempoConclusao: Number(curso.tempoConclusao) || 0,
                    modulosConcluidos: concluidos,
                    percentual: modulos > 0 ? Math.round((concluidos / modulos) * 100) : 0,
                    concluido: modulos > 0 && concluidos >= modulos,
                    ultimoAcesso: feito?.ultimoAcesso ?? null
                };
            });
        })();

        cursosEmMemoria.catch(() => { cursosEmMemoria = null; });
        return cursosEmMemoria;
    },

    emAndamento(lista) {
        const iniciados = lista.filter(c => c.modulosConcluidos > 0 && !c.concluido);
        if (iniciados.length === 0) return null;

        return [...iniciados].sort((a, b) =>
            String(b.ultimoAcesso ?? "").localeCompare(String(a.ultimoAcesso ?? "")) ||
            b.percentual - a.percentual
        )[0];
    },

    limparCache() {
        cursosEmMemoria = null;
    },

    url: (curso) => `../html/curso.html?id=${encodeURIComponent(curso.id)}`
};

const regras = {
    nav: {},
    paginas: {
        administrativo: ["admin"]
    }
};

const paginaInicial = "home";
const paginaLogin = "login";

function semAcento(texto) {
    return String(texto ?? "")
        .normalize("NFD")
        .replace(/[̀-ͯ]/g, "")
        .toLowerCase()
        .trim();
}

export const acesso = {
    regras,

    cargoAtual: () => sessao.perfil(),
    cargos: () => Object.keys(sessao.perfis),

    paginaAtual() {
        const caminho = window.location.pathname.replace(/\.html$/, "");
        return semAcento(caminho.substring(caminho.lastIndexOf("/") + 1));
    },

    pode(tipo, alvo, cargo = this.cargoAtual()) {
        const lista = this.regras[tipo]?.[semAcento(alvo)];
        return lista === undefined || lista.includes(cargo);
    },

    veBotao(alvo, cargo = this.cargoAtual()) {
        return this.pode("nav", alvo, cargo) && this.pode("paginas", alvo, cargo);
    },

    alternar(tipo, alvo, cargo, permitido) {
        if (!(tipo in this.regras)) throw new Error(`Tipo de regra inválido: ${tipo}`);
        if (!this.cargos().includes(cargo)) throw new Error(`Cargo inválido: ${cargo}`);

        const chave = semAcento(alvo);
        const ligado = permitido ?? !this.pode(tipo, chave, cargo);

        const atuais = new Set(this.regras[tipo][chave] ?? this.cargos());
        if (ligado) atuais.add(cargo); else atuais.delete(cargo);

        if (atuais.size === this.cargos().length) delete this.regras[tipo][chave];
        else this.regras[tipo][chave] = [...atuais];

        return ligado;
    },

    aplicarNav() {
        document.querySelectorAll("nav [data-nav]").forEach(item => {
            const visivel = this.veBotao(item.dataset.nav);
            item.hidden = !visivel;
            item.style.display = visivel ? "" : "none";
        });
    },

    protegerPagina() {
        const pagina = this.paginaAtual();

        if (pagina === paginaLogin) {
            if (sessao.logado() && !modoTeste) window.location.replace(`../html/${paginaInicial}.html`);
            return true;
        }

        if (!sessao.logado()) {
            window.location.replace(`../html/${paginaLogin}.html`);
            return false;
        }

        if (this.pode("paginas", pagina)) return true;

        if (pagina === paginaInicial) {
            document.body.innerHTML = "<p style=\"padding:32px\">Seu cargo não tem acesso a esta página.</p>";
        } else {
            window.location.replace(`../html/${paginaInicial}.html`);
        }
        return false;
    }
};

export function escapar(texto) {
    return String(texto ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
}

export function capitalizar(texto) {
    const valor = String(texto ?? "");
    return valor.charAt(0).toUpperCase() + valor.slice(1);
}

const tiposDeInput = { texto: "text", numero: "number", data: "date", imagem: "text" };

// Lê a imagem escolhida, reduz (lado maior até `lado` px; com `quadrado`, recorta o centro) e devolve data URL JPEG.
export function reduzirImagem(arquivo, { lado = 1600, quadrado = false } = {}) {
    return new Promise((ok, falhou) => {
        const url = URL.createObjectURL(arquivo);
        const img = new Image();
        img.onload = () => {
            const corte = Math.min(img.width, img.height);
            const largura = quadrado ? corte : img.width;
            const altura = quadrado ? corte : img.height;
            const escala = Math.min(1, lado / Math.max(largura, altura));
            const canvas = document.createElement("canvas");
            canvas.width = Math.round(largura * escala);
            canvas.height = Math.round(altura * escala);
            const contexto = canvas.getContext("2d");
            contexto.fillStyle = "#fff";   // PNG transparente vira fundo branco no JPEG
            contexto.fillRect(0, 0, canvas.width, canvas.height);
            contexto.drawImage(img, (img.width - largura) / 2, (img.height - altura) / 2, largura, altura,
                0, 0, canvas.width, canvas.height);
            URL.revokeObjectURL(url);
            ok(canvas.toDataURL("image/jpeg", 0.85));
        };
        img.onerror = () => {
            URL.revokeObjectURL(url);
            falhou(new Error("Não foi possível ler essa imagem. Use PNG, JPG ou WEBP."));
        };
        img.src = url;
    });
}

function normalizarValor(campo, valor) {
    const texto = String(valor ?? "").trim();
    if (texto === "") return null;
    return campo.tipo === "numero" || campo.inteiro ? Number(texto) : texto;
}

export const formulario = {
    idCampo(prefixo, campo) {
        return `${prefixo}${capitalizar(campo.nome)}`;
    },

    idErro(prefixo, campo) {
        return `${this.idCampo(prefixo, campo)}Erro`;
    },

    gerarControle(prefixo, campo, valor) {
        const id = this.idCampo(prefixo, campo);
        const atual = valor ?? campo.padrao ?? "";
        const descrito = `aria-describedby="${this.idErro(prefixo, campo)}"`;

        if (campo.tipo === "selecao") {
            const opcoes = [...campo.opcoes];
            if (atual !== "" && !opcoes.some(opcao => String(opcao.valor) === String(atual))) {
                opcoes.push({ valor: atual, texto: String(atual) });
            }
            const html = opcoes
                .map(opcao => `<option value="${escapar(opcao.valor)}"${String(opcao.valor) === String(atual) ? " selected" : ""}>${escapar(opcao.texto)}</option>`)
                .join("");
            return `<select id="${id}" name="${escapar(campo.nome)}" ${descrito}>${html}</select>`;
        }

        const atributos = [
            `type="${tiposDeInput[campo.tipo] ?? "text"}"`,
            `id="${id}"`,
            `name="${escapar(campo.nome)}"`,
            descrito,
            atual !== "" ? `value="${escapar(atual)}"` : "",
            campo.minimo !== undefined ? `min="${campo.minimo}" step="1"` : "",
            campo.tamanhoMaximo ? `maxlength="${campo.tamanhoMaximo}"` : "",
            campo.obrigatorio ? "required" : ""
        ].filter(Boolean).join(" ");
        if (campo.tipo !== "imagem") return `<input ${atributos} />`;

        // campo de imagem: link/caminho digitado ou arquivo enviado ao servidor (o caminho volta para o campo)
        return `
            <div class="controleImagem">
                <input ${atributos} />
                <button type="button" class="botaoEnviarImagem" data-para="${id}">Enviar arquivo</button>
                <input type="file" accept="image/png,image/jpeg,image/webp" hidden data-para="${id}" />
            </div>`;
    },

    ligarImagens(form) {
        form.querySelectorAll(".botaoEnviarImagem").forEach(botao => {
            const arquivo = form.querySelector(`input[type="file"][data-para="${botao.dataset.para}"]`);
            const campo = form.querySelector(`#${botao.dataset.para}`);

            botao.addEventListener("click", () => arquivo.click());
            arquivo.addEventListener("change", async () => {
                const escolhido = arquivo.files[0];
                arquivo.value = "";
                if (!escolhido) return;

                botao.disabled = true;
                botao.textContent = "Enviando...";
                this.mensagem(form, "");
                try {
                    const { url } = await banco.enviar("POST", rota.uploadImagens, { imagem: await reduzirImagem(escolhido) });
                    campo.value = url;
                    this.mensagem(form, "Imagem enviada. Salve para aplicar.", "sucesso");
                } catch (erro) {
                    this.mensagem(form, erro.message || "Não foi possível enviar a imagem.", "erro");
                } finally {
                    botao.disabled = false;
                    botao.textContent = "Enviar arquivo";
                }
            });
        });
    },

    gerarCampo(prefixo, campo, valor) {
        return `
            <div class="campoFormulario">
                <label for="${this.idCampo(prefixo, campo)}">${escapar(campo.rotulo)}${campo.obrigatorio ? " *" : ""}</label>
                ${this.gerarControle(prefixo, campo, valor)}
                ${campo.dica ? `<small class="dicaFormulario">${escapar(campo.dica)}</small>` : ""}
                <p class="erroFormulario" id="${this.idErro(prefixo, campo)}" role="alert" hidden></p>
            </div>`;
    },

    gerar({ prefixo, titulo, descricao = "", campos, valores = {}, rotuloEnviar = "Salvar", cancelavel = false }) {
        return `
            <form id="${prefixo}Formulario" class="formulario" novalidate>
                <h3>${escapar(titulo)}</h3>
                <p class="descricaoFormulario">${escapar(descricao)} Campos com * são obrigatórios.</p>
                <div class="camposFormulario">${campos.map(campo => this.gerarCampo(prefixo, campo, valores[campo.nome])).join("")}</div>
                <p class="mensagemFormulario" role="status" hidden></p>
                <div class="botoesFormulario">
                    <button type="submit" class="botaoEnviar">${escapar(rotuloEnviar)}</button>
                    ${cancelavel ? `<button type="button" class="botaoCancelar">Cancelar</button>` : ""}
                </div>
            </form>`;
    },

    ler(form, campos) {
        return Object.fromEntries(
            campos.map(campo => [campo.nome, normalizarValor(campo, form.elements[campo.nome]?.value)])
        );
    },

    validar(campos, valores) {
        const erros = {};

        campos.forEach(campo => {
            const valor = valores[campo.nome];

            if (valor === null) {
                if (campo.obrigatorio) erros[campo.nome] = "Preencha este campo.";
                return;
            }
            if (campo.tipo === "numero") {
                if (!Number.isInteger(valor)) erros[campo.nome] = "Informe um número inteiro.";
                else if (campo.minimo !== undefined && valor < campo.minimo) erros[campo.nome] = `O valor mínimo é ${campo.minimo}.`;
            }
            if (campo.tamanhoMaximo && String(valor).length > campo.tamanhoMaximo) {
                erros[campo.nome] = `Use no máximo ${campo.tamanhoMaximo} caracteres.`;
            }
        });

        return erros;
    },

    mostrarErros(prefixo, campos, erros) {
        campos.forEach(campo => {
            const erro = document.getElementById(this.idErro(prefixo, campo));
            if (erro) {
                erro.textContent = erros[campo.nome] ?? "";
                erro.hidden = !erros[campo.nome];
            }
            document.getElementById(this.idCampo(prefixo, campo))?.setAttribute("aria-invalid", String(Boolean(erros[campo.nome])));
        });

        const primeiro = campos.find(campo => erros[campo.nome]);
        if (primeiro) document.getElementById(this.idCampo(prefixo, primeiro))?.focus();
        return Boolean(primeiro);
    },

    mensagem(form, texto, tipo = "") {
        const elemento = form.querySelector(".mensagemFormulario");
        if (!elemento) return;
        elemento.textContent = texto;
        elemento.dataset.tipo = tipo;
        elemento.hidden = !texto;
    },

    alterados(campos, valores, original = {}) {
        return Object.fromEntries(
            campos
                .filter(campo => valores[campo.nome] !== normalizarValor(campo, original[campo.nome]))
                .map(campo => [campo.nome, valores[campo.nome]])
        );
    }
};

export const imagemPadrao = "../rsc/template.webp";

export function urlImagem(valor, padrao = imagemPadrao) {
    const texto = String(valor ?? "").trim();
    if (!texto) return padrao;
    if (/^(https?:|data:|\.\.\/|\/\/)/i.test(texto)) return texto;
    return `../${texto.replace(/^\/+/, "")}`;
}

export function reservarImagens(raiz, padrao = imagemPadrao) {
    raiz.querySelectorAll("img").forEach(imagem => {
        imagem.addEventListener("error", () => { imagem.src = padrao; }, { once: true });
    });
}

export const regioes = ["Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul"];

export function opcoesDe(valores) {
    return valores.map(valor => ({ valor, texto: capitalizar(valor) }));
}

export const gestao = {
    nome: "",
    titulo: "",
    descricao: "",
    singular: "",
    feminino: false,
    destino: "",
    rota: "",

    elemento: null,
    itens: null,
    erroDeCarga: false,
    camposAtuais: [],
    itemEmEdicao: null,
    pedido: 0,

    async campos() {
        throw new Error(`${this.nome}: implemente campos()`);
    },

    colunas() {
        throw new Error(`${this.nome}: implemente colunas()`);
    },

    nomeDe(item) {
        return item.titulo ?? item.nome ?? "";
    },

    permitido() {
        return sessao.ehAdmin();
    },

    sufixo() {
        return this.feminino ? "a" : "o";
    },

    textoNovo() {
        return `Nov${this.sufixo()} ${this.singular}`;
    },

    textoEdicao() {
        return `Editar ${this.singular}`;
    },

    textoCriado(item) {
        return `${capitalizar(this.singular)} "${this.nomeDe(item)}" cadastrad${this.sufixo()}.`;
    },

    textoEditado(item) {
        return `${capitalizar(this.singular)} "${this.nomeDe(item)}" atualizad${this.sufixo()}.`;
    },

    prefixo() {
        return `gestao${capitalizar(this.nome)}`;
    },

    ref(seletor) {
        return this.elemento.querySelector(seletor);
    },

    esqueleto() {
        const prefixo = this.prefixo();
        const cabecalho = this.colunas()
            .map(coluna => `<th scope="col">${escapar(coluna.rotulo)}</th>`)
            .join("");

        return `
            <div class="cabecalhoGestao">
                <div>
                    <h3>${escapar(this.titulo)}</h3>
                    <p class="descricaoGestao">${escapar(this.descricao)}</p>
                </div>
                <button type="button" class="botaoSeta" aria-expanded="false" aria-controls="${prefixo}Corpo"
                    aria-label="Mostrar o gerenciamento de ${escapar(this.titulo.toLowerCase())}"
                    title="Mostrar o gerenciamento de ${escapar(this.titulo.toLowerCase())}"><span class="seta" aria-hidden="true"></span></button>
            </div>
            <div class="corpoGestao" id="${prefixo}Corpo" hidden>
                <div class="barraGestao">
                    <input class="buscaTabela" type="search" placeholder="Buscar ${escapar(this.singular)}" aria-label="Buscar ${escapar(this.singular)}" />
                    <button type="button" class="botaoMais" aria-expanded="false" aria-controls="${prefixo}PainelFormulario"
                        aria-label="Adicionar ${escapar(this.singular)}" title="Adicionar ${escapar(this.singular)}">+</button>
                </div>
                <p class="mensagemGestao mensagemFormulario" role="status" hidden></p>
                <div class="areaFormulario" id="${prefixo}PainelFormulario" hidden></div>
                <div class="tabelaRolagem">
                    <table>
                        <thead><tr>${cabecalho}<th scope="col">Ações</th></tr></thead>
                        <tbody></tbody>
                    </table>
                </div>
                <p class="avisoTabela" role="status" hidden></p>
                <p class="contadorTabela"></p>
            </div>`;
    },

    alternarCorpo() {
        const corpo = this.ref(".corpoGestao");
        const seta = this.ref(".botaoSeta");
        const abrir = corpo.hidden;
        const rotulo = `${abrir ? "Esconder" : "Mostrar"} o gerenciamento de ${this.titulo.toLowerCase()}`;

        corpo.hidden = !abrir;
        seta.setAttribute("aria-expanded", String(abrir));
        seta.setAttribute("aria-label", rotulo);
        seta.title = rotulo;
    },

    async carregar() {
        return buscarTodos(this.rota);
    },

    async recarregar() {
        try {
            this.itens = await this.carregar();
            this.erroDeCarga = false;
        } catch (erro) {
            console.error(`Erro ao buscar "${this.nome}": `, erro);
            this.itens = null;
            this.erroDeCarga = true;
        }
        this.desenharLista();
    },

    avisar(texto) {
        const aviso = this.ref(".avisoTabela");
        aviso.textContent = texto;
        aviso.hidden = !texto;
    },

    gerarLinha(item, colunas) {
        const celulas = colunas.map(coluna => `<td>${escapar(coluna.valor(item))}</td>`).join("");
        const nome = escapar(this.nomeDe(item));
        const emEdicao = this.itemEmEdicao?.id === item.id ? ` class="emEdicao"` : "";

        return `
            <tr${emEdicao}>
                ${celulas}
                <td><button type="button" class="botaoEditar" data-id="${escapar(item.id)}"
                    aria-label="Editar ${escapar(this.singular)} ${nome}">Editar</button></td>
            </tr>`;
    },

    desenharLista() {
        const corpo = this.ref("tbody");
        const contador = this.ref(".contadorTabela");

        if (this.itens === null) {
            corpo.innerHTML = "";
            contador.textContent = "";
            this.avisar(this.erroDeCarga ? "Não foi possível carregar os dados agora." : "Carregando...");
            return;
        }

        const colunas = this.colunas();
        const busca = semAcento(this.ref(".buscaTabela").value);
        const visiveis = this.itens.filter(item =>
            !busca || semAcento(colunas.map(coluna => coluna.valor(item)).join(" ")).includes(busca)
        );

        corpo.innerHTML = visiveis.map(item => this.gerarLinha(item, colunas)).join("");
        contador.textContent = this.itens.length ? `Exibindo ${visiveis.length} de ${this.itens.length}` : "";

        if (this.itens.length === 0) this.avisar(`Nenhum ${this.singular} cadastrado.`);
        else if (visiveis.length === 0) this.avisar("Nenhum resultado para a busca.");
        else this.avisar("");
    },

    mensagem(texto, tipo = "aviso") {
        const mensagem = this.ref(".mensagemGestao");
        mensagem.textContent = texto;
        mensagem.dataset.tipo = tipo;
        mensagem.hidden = !texto;
    },

    async abrirFormulario(item = null) {
        const pedido = ++this.pedido;
        const campos = await this.campos();
        if (pedido !== this.pedido) return;

        this.mensagem("");
        this.camposAtuais = campos;
        this.itemEmEdicao = item;

        const area = this.ref(".areaFormulario");
        area.innerHTML = formulario.gerar({
            prefixo: this.prefixo(),
            titulo: item ? `${this.textoEdicao()}: ${this.nomeDe(item)}` : this.textoNovo(),
            descricao: this.destino,
            campos,
            valores: item ?? {},
            rotuloEnviar: item ? "Salvar alterações" : "Cadastrar",
            cancelavel: true
        });

        const form = area.querySelector("form");
        form.addEventListener("submit", (evento) => this.enviar(evento));
        form.querySelector(".botaoCancelar").addEventListener("click", () => this.fecharFormulario());
        formulario.ligarImagens(form);

        area.hidden = false;
        this.ref(".botaoMais").setAttribute("aria-expanded", "true");
        this.desenharLista();
        form.elements[campos[0].nome]?.focus();
    },

    fecharFormulario() {
        this.pedido++;
        const idEditado = this.itemEmEdicao?.id;
        this.itemEmEdicao = null;

        const area = this.ref(".areaFormulario");
        area.hidden = true;
        area.innerHTML = "";

        const botaoMais = this.ref(".botaoMais");
        botaoMais.setAttribute("aria-expanded", "false");
        this.desenharLista();

        const botaoEditar = idEditado === undefined ? null : this.ref(`.botaoEditar[data-id="${idEditado}"]`);
        (botaoEditar ?? botaoMais).focus();
    },

    alternarFormulario() {
        if (this.ref(".areaFormulario").hidden) this.abrirFormulario();
        else this.fecharFormulario();
    },

    async criar(valores) {
        const corpo = Object.fromEntries(Object.entries(valores).filter(([, valor]) => valor !== null));
        return banco.enviar("POST", this.rota, corpo);
    },

    async editar(item, valores) {
        const mudancas = formulario.alterados(this.camposAtuais, valores, item);
        if (Object.keys(mudancas).length === 0) return null;

        const resposta = await banco.enviar("PATCH", `${this.rota}/${encodeURIComponent(item.id)}`, mudancas);
        return { ...item, ...mudancas, ...(resposta ?? {}) };
    },

    mensagemDeErro(erro, acao) {
        if (!(erro instanceof ApiErro)) return `Não foi possível ${acao}. Tente novamente.`;
        if (erro.status === 0) return "Não foi possível conectar ao servidor.";
        if (erro.semPermissao) return `Seu perfil não tem permissão para ${acao}.`;
        if (erro.status === 405 || (erro.naoEncontrado && erro.message === "Not Found")) {
            const rota = acao === "editar" ? `PATCH ${this.rota}/{id}` : `POST ${this.rota}`;
            return `O servidor ainda não tem a rota para ${acao} ${this.singular} (${rota}).`;
        }
        return erro.message;
    },

    async enviar(evento) {
        evento.preventDefault();

        const form = evento.currentTarget;
        const botao = form.querySelector(".botaoEnviar");
        const editando = this.itemEmEdicao;

        formulario.mensagem(form, "");
        const valores = formulario.ler(form, this.camposAtuais);
        const erros = formulario.validar(this.camposAtuais, valores);
        if (formulario.mostrarErros(this.prefixo(), this.camposAtuais, erros)) return;

        botao.disabled = true;
        try {
            const salvo = editando ? await this.editar(editando, valores) : await this.criar(valores);
            await this.depoisDeSalvar(salvo, editando);
        } catch (erro) {
            formulario.mensagem(form, this.mensagemDeErro(erro, editando ? "editar" : "cadastrar"), "erro");
            botao.disabled = false;
        }
    },

    async depoisDeSalvar(salvo, editando) {
        this.fecharFormulario();

        if (salvo === null) {
            this.mensagem("Nenhuma alteração para salvar.");
            return;
        }

        this.mensagem(editando ? this.textoEditado(salvo) : this.textoCriado(salvo), "sucesso");
        await this.recarregar();
        await this.aoSalvar(salvo, editando);
    },

    async aoSalvar() { },

    render() {
        this.elemento = document.querySelector(`[data-gestao="${this.nome}"]`);
        if (!this.elemento || !this.permitido()) return;

        this.elemento.innerHTML = `<article class="painelGestao">${this.esqueleto()}</article>`;
        this.elemento.hidden = false;

        this.ref(".botaoSeta").addEventListener("click", () => this.alternarCorpo());
        this.ref(".botaoMais").addEventListener("click", () => this.alternarFormulario());
        this.ref(".buscaTabela").addEventListener("input", () => this.desenharLista());
        this.ref("tbody").addEventListener("click", (evento) => {
            const botao = evento.target.closest("button[data-id]");
            const item = botao && this.itens?.find(i => String(i.id) === botao.dataset.id);
            if (item) this.abrirFormulario(item);
        });

        this.desenharLista();
        this.recarregar();
    }
};

gestao.eventos = {
    __proto__: gestao,

    nome: "eventos",
    titulo: "Eventos",
    descricao: "Eventos das páginas Comunidade, Carreiras e Home.",
    singular: "evento",
    destino: "Aparece nas páginas Comunidade, Carreiras e Home (conforme o status e a data).",
    rota: rota.eventos,

    parceiros: [],

    async carregar() {
        const [eventos, parceiros] = await Promise.all([
            super.carregar(),
            buscarTodos(rota.parceiros).catch(() => [])
        ]);
        this.parceiros = parceiros;
        return eventos;
    },

    nomeDe: (evento) => evento.nome,

    colunas() {
        const nomeDoParceiro = (evento) => this.parceiros.find(parceiro => parceiro.id === evento.parceiroId)?.nome ?? "";

        return [
            { rotulo: "Nome", valor: (evento) => evento.nome },
            { rotulo: "Data", valor: (evento) => formatar.data(evento.data) },
            { rotulo: "Status", valor: (evento) => formatar.status(evento.status) },
            { rotulo: "Vagas", valor: (evento) => evento.vagas },
            { rotulo: "Parceiro", valor: nomeDoParceiro },
            { rotulo: "Região", valor: (evento) => evento.regiao ?? "" }
        ];
    },

    async campos() {
        return [
            { nome: "nome", rotulo: "Nome do evento", tipo: "texto", obrigatorio: true, tamanhoMaximo: 120 },
            { nome: "data", rotulo: "Data", tipo: "data", obrigatorio: true },
            { nome: "local", rotulo: "Local", tipo: "texto", tamanhoMaximo: 200 },
            {
                nome: "regiao", rotulo: "Região", tipo: "selecao",
                opcoes: [{ valor: "", texto: "Sem região" }, ...regioes.map(regiao => ({ valor: regiao, texto: regiao }))]
            },
            { nome: "vagas", rotulo: "Vagas no evento", tipo: "numero", obrigatorio: true, minimo: 0, padrao: 0 },
            {
                nome: "status", rotulo: "Status", tipo: "selecao", obrigatorio: true, padrao: "planejado",
                opcoes: opcoesDe(["planejado", "realizado", "cancelado"])
            },
            { nome: "responsavel", rotulo: "Responsável", tipo: "texto", tamanhoMaximo: 80 },
            {
                nome: "parceiroId", rotulo: "Parceiro", tipo: "selecao", inteiro: true,
                opcoes: [
                    { valor: "", texto: "Sem parceiro" },
                    ...this.parceiros.map(parceiro => ({ valor: String(parceiro.id), texto: parceiro.nome }))
                ]
            },
            {
                nome: "imagem", rotulo: "Imagem", tipo: "imagem", tamanhoMaximo: 300,
                dica: "Opcional. Envie um arquivo ou informe um link ou caminho em client/rsc, ex.: rsc/eventos/feira_virtual.jpg. Vazio usa a imagem padrão."
            }
        ];
    }
};

const avatarPadrao = "../rsc/icones/avatar.png";

export const menuUsuario = {
    menu: null,
    link: null,
    avatar: null,
    larguraAnterior: 0,

    montar() {
        this.avatar = document.getElementById("avatar");
        this.link = this.avatar?.closest("a") ?? null;
        if (!this.link || this.menu) return;

        this.menu = document.createElement("div");
        this.menu.id = "menuUsuario";
        this.menu.setAttribute("role", "menu");
        this.menu.hidden = true;
        this.menu.innerHTML = `
            <p><span id="menuUsuarioNome"></span><small id="menuUsuarioPerfil"></small></p>
            <a href="../html/perfil.html" role="menuitem">Ver perfil</a>
            <button type="button" id="botaoSair" role="menuitem">Sair</button>`;
        document.body.append(this.menu);

        this.link.setAttribute("role", "button");
        this.link.setAttribute("aria-haspopup", "menu");
        this.link.setAttribute("aria-controls", this.menu.id);
        this.link.setAttribute("aria-expanded", "false");

        this.atualizar();
        this.ligarEventos();
    },

    atualizar() {
        if (!this.menu) return;

        const usuario = sessao.usuario();
        this.menu.querySelector("#menuUsuarioNome").textContent = usuario?.nome ?? "";
        this.menu.querySelector("#menuUsuarioPerfil").textContent = sessao.rotuloPerfil();

        this.avatar.onerror = () => {
            this.avatar.onerror = null;
            this.avatar.src = avatarPadrao;
        };
        this.avatar.src = urlImagem(usuario?.imagem, avatarPadrao);
    },

    ligarEventos() {
        this.larguraAnterior = document.documentElement.clientWidth;

        this.link.addEventListener("click", (e) => {
            e.preventDefault();
            this.alternar(e.detail === 0);
        });
        this.link.addEventListener("keydown", (e) => {
            if (e.key === " " || e.key === "ArrowDown") {
                e.preventDefault();
                this.abrir(true);
            }
        });

        this.menu.addEventListener("keydown", (e) => this.teclado(e));
        this.menu.querySelector("#botaoSair").addEventListener("click", () => this.sair());
        this.menu.querySelector("a").addEventListener("click", () => this.fechar());

        document.addEventListener("click", (e) => {
            if (!this.menu.hidden && !this.menu.contains(e.target) && !this.link.contains(e.target)) this.fechar();
        });
        document.addEventListener("keydown", (e) => {
            if (e.key === "Escape" && !this.menu.hidden) {
                this.fechar();
                this.link.focus();
            }
        });

        document.addEventListener("menu:aberto", (e) => {
            if (e.detail !== "usuario") this.fechar();
        });

        window.addEventListener("resize", () => {
            const largura = document.documentElement.clientWidth;
            if (largura === this.larguraAnterior) return;

            this.larguraAnterior = largura;
            if (!this.menu.hidden) this.posicionar();
        });
    },

    itens() {
        return [...this.menu.querySelectorAll("[role=menuitem]")];
    },

    teclado(e) {
        const itens = this.itens();
        const atual = itens.indexOf(document.activeElement);

        const destino = {
            ArrowDown: itens[(atual + 1) % itens.length],
            ArrowUp: itens[(atual - 1 + itens.length) % itens.length],
            Home: itens[0],
            End: itens[itens.length - 1]
        }[e.key];

        if (destino) {
            e.preventDefault();
            destino.focus();
        } else if (e.key === "Tab") {
            this.fechar();
        }
    },

    alternar(focarNoMenu = false) {
        if (this.menu.hidden) this.abrir(focarNoMenu);
        else this.fechar();
    },

    posicionar() {
        const caixa = this.link.getBoundingClientRect();
        this.menu.style.top = `${caixa.bottom + window.scrollY + 8}px`;
        this.menu.style.right = `${document.documentElement.clientWidth - caixa.right}px`;
    },

    abrir(focarNoMenu = false) {
        document.dispatchEvent(new CustomEvent("menu:aberto", { detail: "usuario" }));

        this.posicionar();
        this.menu.hidden = false;
        this.link.setAttribute("aria-expanded", "true");
        if (focarNoMenu) this.itens()[0]?.focus();
    },

    fechar() {
        if (!this.menu || this.menu.hidden) return;
        this.menu.hidden = true;
        this.link.setAttribute("aria-expanded", "false");
    },

    sair() {
        sessao.sair();
        window.location.replace(`../html/${paginaLogin}.html`);
    }
};

            async function aplicarModoTeste() {
                let sessaoDeTeste = false;
                try { sessaoDeTeste = sessionStorage.getItem(marcaModoTeste) === "1"; } catch { }

                if (!modoTeste) {
                    // sessão aberta pelo modo de teste, ou de uma versão antiga sem token: entra de novo
                    if (sessaoDeTeste || (sessao.perfil() && !sessao.token())) sessao.sair();
                    try { sessionStorage.removeItem(marcaModoTeste); } catch { }
                    return;
                }

                console.warn(`MODO DE TESTE ativo (global.js): login automático com o perfil "${perfilModoTeste}".`);
                if (sessao.logado() && (!sessaoDeTeste || sessao.perfil() === perfilModoTeste)) return;
                try {
                    sessao.entrar(await banco.enviar("POST", rota.login, contasModoTeste[perfilModoTeste]));
                    sessionStorage.setItem(marcaModoTeste, "1");
                } catch (erro) {
                    console.error("Modo de teste: não foi possível entrar com a conta de teste.", erro);
                }
            }
            await aplicarModoTeste();
            acesso.protegerPagina();

footer.render();
header.render();
nav.render().then(() => {
    acesso.aplicarNav();
    menuUsuario.montar();
});