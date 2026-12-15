import { banco, ApiErro, sessao } from "./banco.js";
<<<<<<< HEAD
import { cursos, formatar, formulario, menuUsuario, urlImagem } from "./global.js";
=======
import { cursos, formatar, formulario, menuUsuario, reduzirImagem } from "./global.js";
>>>>>>> 72e16eb5870e88f0712b204a423b528a82f4368d
import { rota } from "./rotas.js";

const avatarPadrao = "../rsc/icones/avatar.png";

let dadosEmMemoria = null;

function dadosDoUsuario() {
    dadosEmMemoria ??= banco.buscar(rota.perfil).catch(erro => {
        console.info("Dados do perfil indisponíveis (rota ainda não conectada):", erro.message);
        return null;
    });
    return dadosEmMemoria;
}

const usuario = {
    dados: () => dadosDoUsuario(),
    nome: async () => (await dadosDoUsuario())?.nome ?? null,
    emprego: async () => (await dadosDoUsuario())?.emprego ?? null,
    imagem: async () => (await dadosDoUsuario())?.imagem ?? null,
    eventosAtendidos: async () => (await dadosDoUsuario())?.eventosAtendidos ?? null,
    vagasCandidatadas: async () => (await dadosDoUsuario())?.vagasCandidatadas ?? null,

    async cursos() {
        try {
            return await cursos.comProgresso();
        } catch {
            return null;
        }
    },

    async salvar(mudancas) {
        const resposta = await banco.enviar("PATCH", rota.perfil, mudancas);
        const novo = { ...((await dadosDoUsuario()) ?? {}), ...mudancas, ...(resposta ?? {}) };
        dadosEmMemoria = Promise.resolve(novo);

        const daSessao = sessao.usuario() ?? {};
        sessao.atualizarUsuario({
            nome: novo.nome ?? daSessao.nome,
            imagem: "imagem" in novo ? novo.imagem : (daSessao.imagem ?? null)
        });
        return novo;
    },

    async trocarFoto(arquivo) {
        const resposta = await banco.enviar("PUT", rota.perfilImagem, { imagem: await reduzirImagem(arquivo, { lado: 256, quadrado: true }) });
        dadosEmMemoria = Promise.resolve(resposta);
        sessao.atualizarUsuario({ imagem: resposta?.imagem ?? null });
        return resposta;
    }
};

const edicao = {
    prefixo: "perfilEdicao",
    originais: {},
    temporizador: null,

    campos: [
        { nome: "nome", rotulo: "Nome", tipo: "texto", obrigatorio: true, tamanhoMaximo: 120 },
        {
            nome: "imagem", rotulo: "Foto de perfil", tipo: "texto", tamanhoMaximo: 300,
            dica: "Opcional. URL ou caminho, ex.: /rsc/icones/avatar.png. Para enviar um arquivo, use \"Trocar foto\"."
        }
    ],

    elemento: (id) => document.getElementById(id),

    sincronizar() {
        this.elemento("secaoEdicaoPerfil").hidden =
            this.elemento("painelEdicaoPerfil").hidden && this.elemento("mensagemPerfil").hidden;
    },

    avisar(texto, tipo = "sucesso") {
        const mensagem = this.elemento("mensagemPerfil");
        mensagem.textContent = texto;
        mensagem.dataset.tipo = tipo;
        mensagem.hidden = !texto;
        this.sincronizar();

        clearTimeout(this.temporizador);
        if (texto) this.temporizador = setTimeout(() => this.avisar(""), 5000);
    },

    async valoresAtuais() {
        const dados = await usuario.dados();
        const daSessao = sessao.usuario() ?? {};
        return {
            nome: dados?.nome ?? daSessao.nome ?? "",
            emprego: dados?.emprego ?? "",
            imagem: dados?.imagem ?? daSessao.imagem ?? ""
        };
    },

    async abrir() {
        this.avisar("");
        this.originais = await this.valoresAtuais();

        const painel = this.elemento("painelEdicaoPerfil");
        painel.innerHTML = formulario.gerar({
            prefixo: this.prefixo,
            titulo: "Editar perfil",
            descricao: "Atualize como você aparece no portal. O cargo não pode ser alterado.",
            campos: this.campos,
            valores: this.originais,
            rotuloEnviar: "Salvar alterações",
            cancelavel: true
        });

        const form = painel.querySelector("form");
        form.addEventListener("submit", (evento) => this.enviar(evento));
        form.querySelector(".botaoCancelar").addEventListener("click", () => this.fechar());

        painel.hidden = false;
        this.elemento("botaoEditarPerfil").setAttribute("aria-expanded", "true");
        this.sincronizar();
        form.elements.nome.focus();
    },

    fechar() {
        const painel = this.elemento("painelEdicaoPerfil");
        painel.hidden = true;
        painel.innerHTML = "";

        const botao = this.elemento("botaoEditarPerfil");
        botao.setAttribute("aria-expanded", "false");
        botao.focus();
        this.sincronizar();
    },

    alternar() {
        if (this.elemento("painelEdicaoPerfil").hidden) this.abrir();
        else this.fechar();
    },

    mensagemDeErro(erro) {
        if (!(erro instanceof ApiErro)) return "Não foi possível salvar. Tente novamente.";
        if (erro.status === 0) return "Não foi possível conectar ao servidor.";
        if (erro.semPermissao) return "Seu perfil não tem permissão para editar estes dados.";
        if (erro.status === 405 || (erro.naoEncontrado && erro.message === "Not Found")) {
            return "O servidor ainda não tem a rota para salvar o perfil.";
        }
        return erro.message;
    },

    async enviar(evento) {
        evento.preventDefault();

        const form = evento.currentTarget;
        const botao = form.querySelector(".botaoEnviar");

        formulario.mensagem(form, "");
        const valores = formulario.ler(form, this.campos);
        const erros = formulario.validar(this.campos, valores);
        if (formulario.mostrarErros(this.prefixo, this.campos, erros)) return;

        const mudancas = formulario.alterados(this.campos, valores, this.originais);
        if (Object.keys(mudancas).length === 0) {
            this.fechar();
            return;
        }

        botao.disabled = true;
        try {
            await usuario.salvar(mudancas);
            await perfil.cabecalho(true);
            menuUsuario.atualizar();
            this.fechar();
            this.avisar("Perfil atualizado.");
        } catch (erro) {
            formulario.mensagem(form, this.mensagemDeErro(erro), "erro");
            botao.disabled = false;
        }
    },

    async enviarFoto() {
        const entrada = this.elemento("inputFotoPerfil");
        const arquivo = entrada.files[0];
        entrada.value = "";
        if (!arquivo) return;

        const botao = this.elemento("botaoTrocarFoto");
        botao.disabled = true;
        this.avisar("");
        try {
            await usuario.trocarFoto(arquivo);
            await perfil.imagem();
            menuUsuario.atualizar();
            this.avisar("Foto atualizada.");
        } catch (erro) {
            const texto = erro instanceof ApiErro ? this.mensagemDeErro(erro) : erro.message;
            this.avisar(texto || "Não foi possível enviar a foto.", "erro");
        } finally {
            botao.disabled = false;
        }
    },

    montar() {
        this.elemento("botaoEditarPerfil")?.addEventListener("click", () => this.alternar());
        this.elemento("botaoTrocarFoto")?.addEventListener("click", () => this.elemento("inputFotoPerfil").click());
        this.elemento("inputFotoPerfil")?.addEventListener("change", () => this.enviarFoto());
    }
};

export const perfil = {
    escapar(texto) {
        return String(texto ?? "")
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#39;");
    },

    async texto(hook, id, limpar = false) {
        const valor = await hook();
        const elemento = document.getElementById(id);
        const vazio = valor === null || valor === undefined || valor === "";
        if (elemento && (limpar || !vazio)) elemento.textContent = vazio ? "" : valor;
    },

    async numero(hook, id) {
        const valor = await hook();
        const elemento = document.getElementById(id);
        if (elemento && Number.isFinite(Number(valor)) && valor !== null) {
            elemento.textContent = Number(valor).toLocaleString("pt-BR");
        }
    },

    async imagem() {
        const foto = document.getElementById("avatarPerfil");
        if (!foto) return;

        foto.onerror = () => {
            foto.onerror = null;
            foto.src = avatarPadrao;
        };
        foto.src = avatarPadrao;
        const url = await usuario.imagem();
        if (url) foto.src = urlImagem(url, avatarPadrao);
    },

    async cabecalho(limpar = false) {
        await Promise.all([
            this.texto(usuario.nome, "perfilNome", limpar),
            this.texto(usuario.emprego, "perfilEmprego", limpar),
            this.imagem()
        ]);
    },

    cardEmProgresso(curso) {
        return `
            <article>
                <h3>${this.escapar(curso.titulo)}</h3>
                <progress max="${curso.modulos}" value="${curso.modulosConcluidos}"></progress>
                <p>${curso.modulosConcluidos} de ${curso.modulos} módulos · ${curso.percentual}%</p>
            </article>`;
    },

    cardConcluido(curso) {
        const tempo = formatar.duracao(curso.tempoConclusao);
        const detalhe = `${curso.modulos} ${curso.modulos === 1 ? "módulo" : "módulos"}${tempo ? ` - ${tempo}` : ""}`;
        return `
            <article>
                <h3>${this.escapar(curso.titulo)}</h3>
                <p>${this.escapar(detalhe)}</p>
                <p class="selo">Concluído</p>
            </article>`;
    },

    grupo(titulo, lista, card, vazio) {
        return `<h2>${titulo} (${lista.length})</h2>` +
            (lista.length ? lista.map(card).join("") : `<p class="aviso">${vazio}</p>`);
    },

    async cursos() {
        const main = document.getElementById("perfilCursos");
        if (!main) return;

        const lista = await usuario.cursos();
        if (lista === null) return;

        const emProgresso = lista.filter(curso => curso.modulosConcluidos > 0 && !curso.concluido);
        const concluidos = lista.filter(curso => curso.concluido);

        main.querySelectorAll("h2, article, .aviso").forEach(el => el.remove());
        main.insertAdjacentHTML("beforeend",
            this.grupo("Em progresso", emProgresso, c => this.cardEmProgresso(c), "Nenhum curso em andamento.") +
            this.grupo("Concluídos", concluidos, c => this.cardConcluido(c), "Nenhum curso concluído ainda."));
    },

    async render() {
        edicao.montar();

        await Promise.all([
            this.cabecalho(),
            this.numero(usuario.eventosAtendidos, "indEventosAtendidos"),
            this.numero(usuario.vagasCandidatadas, "indVagasCandidatadas"),
            this.cursos()
        ]);
    }
};

perfil.render();