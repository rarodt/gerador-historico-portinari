"""
Gerador de Histórico Escolar - Escola Portinari
================================================
MVP em Streamlit + SQLite + FPDF2 (100% gratuito, deploy no Streamlit Community Cloud)

COMO RODAR LOCALMENTE:
    pip install streamlit fpdf2
    streamlit run app.py
"""

import streamlit as st
import sqlite3
from fpdf import FPDF

DB_PATH = "historico.db"

# ----------------------------------------------------------------------
# BANCO DE DADOS
# ----------------------------------------------------------------------

def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS escola (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            nome TEXT, endereco TEXT, cgc TEXT,
            reconhecimento TEXT, diario_oficial TEXT,
            nome_diretora TEXT, aut_diretora TEXT,
            nome_secretario TEXT, aut_secretario TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS disciplinas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT UNIQUE,
            ano_inicio INTEGER DEFAULT 1,
            ano_fim INTEGER DEFAULT 5,
            ch_padrao INTEGER DEFAULT 80,
            ordem INTEGER DEFAULT 0
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS alunos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            numero_historico TEXT,
            nome TEXT,
            data_nasc TEXT,
            natural TEXT,
            uf TEXT,
            nacionalidade TEXT,
            nome_pai TEXT,
            nome_mae TEXT,
            status TEXT DEFAULT 'Cursando',
            ano_serie_atual INTEGER DEFAULT 1,
            turno TEXT,
            ano_letivo_inicio TEXT,
            ano_letivo_fim TEXT,
            data_conclusao TEXT,
            obs TEXT,
            codigo_seguranca TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS notas_anuais (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            aluno_id INTEGER,
            disciplina_id INTEGER,
            ano_serie INTEGER,
            valor TEXT,
            ch INTEGER,
            dispensado INTEGER DEFAULT 0,
            FOREIGN KEY(aluno_id) REFERENCES alunos(id),
            FOREIGN KEY(disciplina_id) REFERENCES disciplinas(id)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS notas_bimestrais (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            aluno_id INTEGER,
            disciplina_id INTEGER,
            bim1 TEXT, bim2 TEXT, bim3 TEXT, bim4 TEXT,
            ch INTEGER,
            faltas INTEGER,
            FOREIGN KEY(aluno_id) REFERENCES alunos(id),
            FOREIGN KEY(disciplina_id) REFERENCES disciplinas(id)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS transferencias (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            aluno_id INTEGER,
            ano_serie TEXT,
            estabelecimento TEXT,
            ano TEXT,
            municipio TEXT,
            estado TEXT,
            FOREIGN KEY(aluno_id) REFERENCES alunos(id)
        )
    """)
    conn.commit()

    cur.execute("SELECT COUNT(*) FROM escola")
    if cur.fetchone()[0] == 0:
        cur.execute("""
            INSERT INTO escola (id, nome, endereco, cgc, reconhecimento, diario_oficial,
                                 nome_diretora, aut_diretora, nome_secretario, aut_secretario)
            VALUES (1, 'ESCOLA PORTINARI',
                    'Rua Fernando Barcelos, 90 - Jardim Caraipe - Tx. de Freitas - BA',
                    '42.001.990/0001-22', '8957', '05/11/99',
                    'Déborah O. Carvalho Nascimento', 'Aut. Nº 9061238/21',
                    'Reginaldo Alves Nascimento', 'Secretário - Aut. Nº 906864/18')
        """)
        conn.commit()

    cur.execute("SELECT COUNT(*) FROM disciplinas")
    if cur.fetchone()[0] == 0:
        # nome, ano_inicio, ano_fim, ch_padrao, ordem
        padrao = [
            ("Português", 1, 5, 360, 0),
            ("Matemática", 1, 5, 240, 1),
            ("História", 1, 5, 120, 2),
            ("Geografia", 1, 5, 40, 3),
            ("Ciências (Iniciação)", 1, 5, 40, 4),
            ("Educação Física (Recreação)", 1, 5, 80, 5),
            ("Educação Artística", 1, 5, 80, 6),
            ("Ensino Religioso", 1, 5, 40, 7),
            ("Inglês", 1, 5, 80, 8),
            ("Literatura", 3, 5, 80, 9),
            ("Espanhol", 3, 5, 40, 10),
            ("Filosofia", 3, 5, 40, 11),
            ("Musicalização", 1, 2, 40, 12),
            ("Informática", 1, 5, 40, 13),
            ("Programa de Saúde", 1, 5, 40, 14),
        ]
        for nome, ini, fim, ch, ordem in padrao:
            cur.execute(
                "INSERT INTO disciplinas (nome, ano_inicio, ano_fim, ch_padrao, ordem) VALUES (?,?,?,?,?)",
                (nome, ini, fim, ch, ordem)
            )
        conn.commit()

    conn.close()


init_db()

# ----------------------------------------------------------------------
# PDF
# ----------------------------------------------------------------------

AZUL = (20, 30, 90)


def cell_border(pdf, w, h, txt="", border=1, align="C", fill=False):
    pdf.cell(w, h, txt, border=border, align=align, fill=fill)


def gerar_pdf(aluno, escola, disciplinas, notas_anuais, notas_bim, transferencias):
    import os
    aluno = dict(aluno)
    aluno["ano_serie_atual"] = int(aluno["ano_serie_atual"] or 1)
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=False)
    pdf.set_margins(10, 10, 10)
    pdf.set_text_color(*AZUL)
    pdf.set_draw_color(*AZUL)

    # ================= PÁGINA 1 =================
    pdf.add_page()

    # Brasões (se os arquivos existirem na raiz do projeto)
    # Logo da Portinari fica abaixo do brasão da Bahia (lado direito), evitando sobrepor o texto
    if os.path.exists("brasao_republica.png"):
        pdf.image("brasao_republica.png", x=15, y=8, w=18)
    if os.path.exists("brasao_bahia.png"):
        pdf.image("brasao_bahia.png", x=178, y=8, w=16)
    if os.path.exists("logo_portinari.png"):
        pdf.image("logo_portinari.png", x=179, y=27, w=14)

    # Cabeçalho (centralizado numa faixa central que não sobrepõe nenhum brasão/logo)
    header_x = 38
    header_w = 134
    pdf.set_xy(header_x, 10)
    pdf.set_font("Helvetica", "B", 16)
    pdf.multi_cell(header_w, 7, escola["nome"], align="C")
    pdf.set_x(header_x)
    pdf.set_font("Helvetica", "", 9)
    pdf.multi_cell(header_w, 4.5, f"1º ao 5º ano do Ensino fundamental em 9 anos - Tx. de Freitas - CGC {escola['cgc']}", align="C")
    pdf.set_x(header_x)
    pdf.multi_cell(header_w, 4.5, escola["endereco"], align="C")
    pdf.ln(1)
    pdf.set_x(header_x)
    pdf.set_font("Helvetica", "", 9)
    pdf.multi_cell(header_w, 4.5, f"Reconhecimento nº {escola['reconhecimento']}   D.O {escola['diario_oficial']}", align="C")
    pdf.set_x(header_x)
    pdf.set_font("Helvetica", "B", 13)
    pdf.multi_cell(header_w, 7, "Histórico Escolar - Ensino Fundamental", align="C")
    pdf.ln(2)

    # Dados do aluno
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(0, 5, f"Nome do Aluno: {aluno['nome']}", ln=1)
    pdf.cell(0, 5, f"Data de Nasc.: {aluno['data_nasc']}   Natural: {aluno['natural']}   "
                   f"UF: {aluno['uf']}   Nacionalidade: {aluno['nacionalidade']}", ln=1)
    pdf.cell(0, 5, f"Nome do Pai: {aluno['nome_pai']}", ln=1)
    pdf.cell(0, 5, f"Nome da Mãe: {aluno['nome_mae']}", ln=1)
    pdf.ln(2)

    # Tabela anual: disciplinas x 1-5 ano (N/C + CH)
    anos = [1, 2, 3, 4, 5]
    col_disc = 55
    largura_total = 190
    col_ano = (largura_total - col_disc) / (len(anos) * 2)

    pdf.set_font("Helvetica", "B", 8)
    cell_border(pdf, col_disc, 5, "ATIVIDADES - ÁREAS DE ESTUDOS")
    for ano in anos:
        pdf.cell(col_ano * 2, 5, f"{ano}º ano", border=1, align="C")
    pdf.ln()
    cell_border(pdf, col_disc, 5, "DISCIPLINAS")
    for ano in anos:
        pdf.cell(col_ano, 5, "N/C", border=1, align="C")
        pdf.cell(col_ano, 5, "CH", border=1, align="C")
    pdf.ln()

    pdf.set_font("Helvetica", "", 8)
    for disc in disciplinas:
        pdf.cell(col_disc, 6, disc["nome"], border=1)
        for ano in anos:
            if ano < disc["ano_inicio"] or ano > disc["ano_fim"]:
                valor, ch = "---", "---"
            else:
                registro = notas_anuais.get((disc["id"], ano))
                if registro and registro["dispensado"]:
                    valor, ch = "I", "I"
                else:
                    valor = registro["valor"] if registro and registro["valor"] else "---"
                    ch = str(registro["ch"]) if registro and registro["ch"] else str(disc["ch_padrao"])
            pdf.cell(col_ano, 6, valor, border=1, align="C")
            pdf.cell(col_ano, 6, ch, border=1, align="C")
        pdf.ln()

    # Linha Carga Horária total
    pdf.set_font("Helvetica", "B", 8)
    pdf.cell(col_disc, 6, "Carga Horária", border=1)
    for ano in anos:
        total_ch = sum(
            notas_anuais[(d["id"], ano)]["ch"] or 0
            for d in disciplinas
            if (d["id"], ano) in notas_anuais and not notas_anuais[(d["id"], ano)]["dispensado"]
            and notas_anuais[(d["id"], ano)]["ch"]
        )
        pdf.cell(col_ano * 2, 6, str(total_ch) if total_ch else "----", border=1, align="C")
    pdf.ln(10)

    # Legenda
    pdf.set_font("Helvetica", "", 8)
    pdf.multi_cell(0, 4.5,
        "LEGENDA:\n"
        "N: Nota   C: Conceito   CH: Carga Horaria Anual\n"
        f"Observação: {aluno['obs'] or ''}"
    )
    pdf.ln(2)

    # Tabela de estudos realizados (transferências)
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(0, 5, "ESTUDOS REALIZADOS NO ENSINO FUNDAMENTAL", ln=1, align="C")
    pdf.set_font("Helvetica", "B", 8)
    c1, c2, c3, c4, c5 = 25, 70, 25, 50, 20
    pdf.cell(c1, 6, "Ano/Série", border=1, align="C")
    pdf.cell(c2, 6, "Nome do Estabelecimento", border=1, align="C")
    pdf.cell(c3, 6, "Ano", border=1, align="C")
    pdf.cell(c4, 6, "Município", border=1, align="C")
    pdf.cell(c5, 6, "Estado", border=1, align="C")
    pdf.ln()
    pdf.set_font("Helvetica", "", 8)
    linhas_por_ano = {t["ano_serie"]: t for t in transferencias}
    for ano_lbl in ["1º ANO", "2º ANO", "3º ANO", "4º ANO", "5º ANO"]:
        t = linhas_por_ano.get(ano_lbl)
        pdf.cell(c1, 6, ano_lbl, border=1, align="C")
        pdf.cell(c2, 6, t["estabelecimento"] if t else escola["nome"], border=1)
        pdf.cell(c3, 6, t["ano"] if t else "", border=1, align="C")
        pdf.cell(c4, 6, t["municipio"] if t else "Tx. de Freitas", border=1, align="C")
        pdf.cell(c5, 6, t["estado"] if t else "BA", border=1, align="C")
        pdf.ln()

    # ================= PÁGINA 2 =================
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 8)
    col_disc2 = 65
    col_bim = 16
    col_ch = 20
    col_falt = 18
    largura_tabela2 = col_disc2 + 4 * col_bim + col_ch + col_falt
    start_x2 = 10 + (190 - largura_tabela2) / 2

    pdf.set_x(start_x2)
    pdf.cell(col_disc2, 10, "ATIVIDADES - ÁREAS DE ESTUDO - DISCIPLINAS", border=1, align="C")
    for b in ["1º\nBIM", "2º\nBIM", "3º\nBIM", "4º\nBIM"]:
        x, y = pdf.get_x(), pdf.get_y()
        pdf.multi_cell(col_bim, 5, b, border=1, align="C")
        pdf.set_xy(x + col_bim, y)
    pdf.cell(col_ch, 10, "CARGA\nHORÁRIA", border=1, align="C")
    pdf.cell(col_falt, 10, "Nº de\nFaltas", border=1, align="C")
    pdf.ln(10)

    pdf.set_font("Helvetica", "", 7.5)
    for disc in disciplinas:
        if disc["ano_inicio"] > aluno["ano_serie_atual"] or disc["ano_fim"] < aluno["ano_serie_atual"]:
            continue
        reg = notas_bim.get(disc["id"])
        pdf.set_x(start_x2)
        pdf.cell(col_disc2, 6, disc["nome"], border=1)
        for campo in ["bim1", "bim2", "bim3", "bim4"]:
            v = reg[campo] if reg and reg[campo] else ""
            pdf.cell(col_bim, 6, v, border=1, align="C")
        ch = str(reg["ch"]) if reg and reg["ch"] else str(disc["ch_padrao"])
        falt = str(reg["faltas"]) if reg and reg["faltas"] is not None else ""
        pdf.cell(col_ch, 6, ch, border=1, align="C")
        pdf.cell(col_falt, 6, falt, border=1, align="C")
        pdf.ln()

    pdf.ln(3)
    pdf.set_font("Helvetica", "", 8)
    pdf.multi_cell(0, 5, f"OBS.: {aluno['obs'] or ''}")
    pdf.ln(3)

    pdf.set_font("Helvetica", "", 9)
    pdf.cell(0, 6, f"Rendimento escolar do aluno no ano letivo de {aluno['ano_letivo_inicio'] or '____'} "
                   f"até {aluno['ano_letivo_fim'] or '__/__/____'}.", ln=1)
    pdf.cell(0, 6, f"Turno: {aluno['turno'] or '____________'}      "
                   f"Ano/Série {aluno['ano_serie_atual']}º ano.", ln=1)
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 7, "C E R T I F I C A D O", ln=1, align="C")
    pdf.set_font("Helvetica", "", 9)

    if aluno["status"] == "Concluido":
        status_txt = aluno["nome"]
        concluiu_txt = f"{aluno['ano_serie_atual']}º ano"
    else:
        status_txt = "(ALUNO EM CURSO)"
        concluiu_txt = "----"

    pdf.multi_cell(0, 6,
        f"Certificamos que {status_txt}\n"
        f"concluiu o {concluiu_txt} do ensino fundamental do ano letivo de {aluno['ano_letivo_fim'] or '----'}\n"
        f"na forma das leis vigentes no País e do Regimento Escolar."
    )
    pdf.ln(2)
    pdf.set_font("Helvetica", "", 8)
    codigo = aluno["codigo_seguranca"] or f"{aluno['numero_historico']} -- ---- -- --"
    pdf.cell(0, 5, f"Código de Segurança: {codigo}", ln=1)
    pdf.ln(2)
    pdf.set_font("Helvetica", "I", 8)
    pdf.cell(0, 5, "( Este documento não contem Emendas ou Rasuras. )", ln=1, align="R")
    pdf.ln(15)

    # Assinaturas
    pdf.set_font("Helvetica", "", 9)
    y_assinatura = pdf.get_y()
    pdf.set_xy(10, y_assinatura)
    pdf.cell(90, 5, "_" * 35, align="C")
    pdf.set_xy(110, y_assinatura)
    pdf.cell(90, 5, "_" * 35, align="C")
    pdf.ln(5)
    pdf.set_x(10)
    pdf.cell(90, 5, escola["nome_diretora"], align="C")
    pdf.set_x(110)
    pdf.cell(90, 5, escola["nome_secretario"], align="C")
    pdf.ln(5)
    pdf.set_x(10)
    pdf.cell(90, 5, "Diretora", align="C")
    pdf.set_x(110)
    pdf.cell(90, 5, "Secretário", align="C")
    pdf.ln(5)
    pdf.set_x(10)
    pdf.cell(90, 5, escola["aut_diretora"], align="C")
    pdf.set_x(110)
    pdf.cell(90, 5, escola["aut_secretario"], align="C")
    pdf.ln(5)
    pdf.set_x(10)
    pdf.cell(90, 5, "Diretor ( Assinatura e carimbo) Reg. Ou Aut.", align="C")
    pdf.set_x(110)
    pdf.cell(90, 5, "Secretário ( Assinatura e Carimbo) Reg. Ou Reg.", align="C")

    return bytes(pdf.output())


# ----------------------------------------------------------------------
# INTERFACE STREAMLIT
# ----------------------------------------------------------------------

st.set_page_config(page_title="Histórico Escolar - Escola Portinari", layout="wide")
st.title("📄 Gerador de Histórico Escolar")

menu = st.sidebar.radio("Menu", ["Dashboard", "Configurações", "Disciplinas", "Alunos", "Notas Anuais",
                                   "Notas Bimestrais", "Transferências", "Gerar Histórico"])
conn = get_conn()

# ---------------- DASHBOARD ----------------
if menu == "Dashboard":
    st.header("📊 Painel Geral")

    total_alunos = conn.execute("SELECT COUNT(*) FROM alunos").fetchone()[0]
    cursando = conn.execute("SELECT COUNT(*) FROM alunos WHERE status='Cursando'").fetchone()[0]
    concluidos = conn.execute("SELECT COUNT(*) FROM alunos WHERE status='Concluido'").fetchone()[0]
    total_discs = conn.execute("SELECT COUNT(*) FROM disciplinas").fetchone()[0]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total de Alunos", total_alunos)
    c2.metric("Cursando", cursando)
    c3.metric("Concluídos", concluidos)
    c4.metric("Disciplinas Cadastradas", total_discs)

    st.divider()

    col_a, col_b = st.columns(2)
    with col_a:
        st.subheader("Acesso Rápido")
        if st.button("➕ Cadastrar Novo Aluno", use_container_width=True):
            st.session_state["menu_redirect"] = "Alunos"
            st.rerun()
        if st.button("📝 Lançar Notas Anuais", use_container_width=True):
            st.session_state["menu_redirect"] = "Notas Anuais"
            st.rerun()
        if st.button("📝 Lançar Notas Bimestrais", use_container_width=True):
            st.session_state["menu_redirect"] = "Notas Bimestrais"
            st.rerun()
        if st.button("📄 Gerar Histórico", use_container_width=True):
            st.session_state["menu_redirect"] = "Gerar Histórico"
            st.rerun()

    with col_b:
        st.subheader("Alunos Recentes")
        recentes = conn.execute("SELECT nome, status, ano_serie_atual FROM alunos ORDER BY id DESC LIMIT 5").fetchall()
        if recentes:
            for r in recentes:
                st.write(f"• **{r['nome']}** — {r['status']} ({int(r['ano_serie_atual'] or 1)}º ano)")
        else:
            st.caption("Nenhum aluno cadastrado ainda.")

# ---------------- CONFIGURAÇÕES DA ESCOLA ----------------
elif menu == "Configurações":
    st.header("Dados da Escola (editável)")
    escola = conn.execute("SELECT * FROM escola WHERE id=1").fetchone()

    with st.form("form_escola"):
        nome = st.text_input("Nome da escola", escola["nome"])
        endereco = st.text_input("Endereço", escola["endereco"])
        cgc = st.text_input("CGC/CNPJ", escola["cgc"])
        reconhecimento = st.text_input("Reconhecimento nº", escola["reconhecimento"])
        diario_oficial = st.text_input("Diário Oficial (D.O)", escola["diario_oficial"])
        nome_diretora = st.text_input("Nome da Diretora", escola["nome_diretora"])
        aut_diretora = st.text_input("Autorização da Diretora", escola["aut_diretora"])
        nome_secretario = st.text_input("Nome do Secretário", escola["nome_secretario"])
        aut_secretario = st.text_input("Autorização do Secretário", escola["aut_secretario"])

        if st.form_submit_button("Salvar"):
            conn.execute("""
                UPDATE escola SET nome=?, endereco=?, cgc=?, reconhecimento=?, diario_oficial=?,
                                   nome_diretora=?, aut_diretora=?, nome_secretario=?, aut_secretario=?
                WHERE id=1
            """, (nome, endereco, cgc, reconhecimento, diario_oficial,
                  nome_diretora, aut_diretora, nome_secretario, aut_secretario))
            conn.commit()
            st.success("Dados da escola atualizados!")

# ---------------- DISCIPLINAS ----------------
elif menu == "Disciplinas":
    st.header("Disciplinas (editável)")

    st.subheader("Adicionar nova disciplina")
    with st.form("nova_disc", clear_on_submit=True):
        c1, c2, c3, c4 = st.columns(4)
        nome = c1.text_input("Nome da disciplina")
        ano_inicio = c2.selectbox("A partir do ano", [1, 2, 3, 4, 5])
        ano_fim = c3.selectbox("Até o ano", [1, 2, 3, 4, 5], index=4)
        ch = c4.number_input("CH anual padrão", min_value=0, value=80, step=10)
        if st.form_submit_button("Adicionar"):
            if nome.strip():
                conn.execute("INSERT INTO disciplinas (nome, ano_inicio, ano_fim, ch_padrao) VALUES (?,?,?,?)",
                             (nome.strip(), ano_inicio, ano_fim, ch))
                conn.commit()
                st.success(f"Disciplina '{nome}' adicionada!")
                st.rerun()

    st.subheader("Disciplinas cadastradas")
    discs = conn.execute("SELECT * FROM disciplinas ORDER BY ordem, nome").fetchall()
    for d in discs:
        c1, c2, c3, c4 = st.columns([3, 2, 2, 1])
        c1.write(d["nome"])
        c2.write(f"{int(d['ano_inicio'])}º ao {int(d['ano_fim'])}º ano")
        c3.write(f"CH: {d['ch_padrao']}h")
        if c4.button("Excluir", key=f"del_disc_{d['id']}"):
            conn.execute("DELETE FROM disciplinas WHERE id=?", (d["id"],))
            conn.commit()
            st.rerun()

# ---------------- ALUNOS ----------------
elif menu == "Alunos":
    st.header("Cadastro de Alunos")

    aba_novo, aba_editar = st.tabs(["➕ Novo Aluno", "✏️ Editar Aluno Existente"])

    with aba_novo:
        with st.form("novo_aluno", clear_on_submit=True):
            c1, c2 = st.columns(2)
            numero_historico = c1.text_input("Nº do Histórico")
            nome = c2.text_input("Nome do Aluno")
            data_nasc = c1.text_input("Data de Nascimento (dd/mm/aaaa)")
            natural = c2.text_input("Natural de")
            uf = c1.text_input("UF", max_chars=2, value="BA")
            nacionalidade = c2.text_input("Nacionalidade", value="Brasileira")
            nome_pai = c1.text_input("Nome do Pai")
            nome_mae = c2.text_input("Nome da Mãe")
            status = c1.selectbox("Status", ["Cursando", "Concluido"])
            ano_serie_atual = c2.selectbox("Ano/Série atual", [1, 2, 3, 4, 5])
            turno = c1.text_input("Turno")
            ano_letivo_inicio = c2.text_input("Ano letivo - início")
            ano_letivo_fim = c1.text_input("Ano letivo - fim / data limite")
            data_conclusao = c2.text_input("Data de conclusão (se concluído)")
            obs = st.text_area("Observação")
            codigo_seguranca = st.text_input("Código de Segurança (opcional)")

            if st.form_submit_button("Cadastrar Aluno"):
                conn.execute("""
                    INSERT INTO alunos (numero_historico, nome, data_nasc, natural, uf, nacionalidade,
                                         nome_pai, nome_mae, status, ano_serie_atual, turno,
                                         ano_letivo_inicio, ano_letivo_fim, data_conclusao, obs, codigo_seguranca)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """, (numero_historico, nome, data_nasc, natural, uf, nacionalidade,
                      nome_pai, nome_mae, status, int(ano_serie_atual), turno,
                      ano_letivo_inicio, ano_letivo_fim, data_conclusao, obs, codigo_seguranca))
                conn.commit()
                st.success(f"Aluno {nome} cadastrado!")

    with aba_editar:
        alunos = conn.execute("SELECT * FROM alunos ORDER BY nome").fetchall()
        if not alunos:
            st.info("Nenhum aluno cadastrado ainda.")
        else:
            aluno_map = {f"{a['nome']} (Nº {a['numero_historico']})": a["id"] for a in alunos}
            sel = st.selectbox("Selecione o aluno para editar", list(aluno_map.keys()))
            aluno_id = aluno_map[sel]
            a = conn.execute("SELECT * FROM alunos WHERE id=?", (aluno_id,)).fetchone()

            with st.form("editar_aluno"):
                c1, c2 = st.columns(2)
                numero_historico = c1.text_input("Nº do Histórico", a["numero_historico"])
                nome = c2.text_input("Nome do Aluno", a["nome"])
                data_nasc = c1.text_input("Data de Nascimento", a["data_nasc"])
                natural = c2.text_input("Natural de", a["natural"])
                uf = c1.text_input("UF", a["uf"], max_chars=2)
                nacionalidade = c2.text_input("Nacionalidade", a["nacionalidade"])
                nome_pai = c1.text_input("Nome do Pai", a["nome_pai"])
                nome_mae = c2.text_input("Nome da Mãe", a["nome_mae"])
                status = c1.selectbox("Status", ["Cursando", "Concluido"],
                                       index=0 if a["status"] == "Cursando" else 1)
                ano_serie_atual = c2.selectbox("Ano/Série atual", [1, 2, 3, 4, 5],
                                                index=int(a["ano_serie_atual"] or 1) - 1)
                turno = c1.text_input("Turno", a["turno"])
                ano_letivo_inicio = c2.text_input("Ano letivo - início", a["ano_letivo_inicio"])
                ano_letivo_fim = c1.text_input("Ano letivo - fim / data limite", a["ano_letivo_fim"])
                data_conclusao = c2.text_input("Data de conclusão", a["data_conclusao"])
                obs = st.text_area("Observação", a["obs"])
                codigo_seguranca = st.text_input("Código de Segurança", a["codigo_seguranca"])

                col_salvar, col_excluir = st.columns(2)
                salvar = col_salvar.form_submit_button("💾 Salvar Alterações")
                excluir = col_excluir.form_submit_button("🗑️ Excluir Aluno")

                if salvar:
                    conn.execute("""
                        UPDATE alunos SET numero_historico=?, nome=?, data_nasc=?, natural=?, uf=?,
                                           nacionalidade=?, nome_pai=?, nome_mae=?, status=?, ano_serie_atual=?,
                                           turno=?, ano_letivo_inicio=?, ano_letivo_fim=?, data_conclusao=?,
                                           obs=?, codigo_seguranca=?
                        WHERE id=?
                    """, (numero_historico, nome, data_nasc, natural, uf, nacionalidade,
                          nome_pai, nome_mae, status, int(ano_serie_atual), turno,
                          ano_letivo_inicio, ano_letivo_fim, data_conclusao, obs, codigo_seguranca, aluno_id))
                    conn.commit()
                    st.success("Dados atualizados com sucesso!")
                    st.rerun()

                if excluir:
                    conn.execute("DELETE FROM alunos WHERE id=?", (aluno_id,))
                    conn.execute("DELETE FROM notas_anuais WHERE aluno_id=?", (aluno_id,))
                    conn.execute("DELETE FROM notas_bimestrais WHERE aluno_id=?", (aluno_id,))
                    conn.execute("DELETE FROM transferencias WHERE aluno_id=?", (aluno_id,))
                    conn.commit()
                    st.warning("Aluno excluído.")
                    st.rerun()

    st.subheader("Todos os alunos cadastrados")
    alunos = conn.execute("SELECT * FROM alunos ORDER BY nome").fetchall()
    for a in alunos:
        st.write(f"**{a['nome']}** - Nº {a['numero_historico']} - Status: {a['status']} - {int(a['ano_serie_atual'] or 1)}º ano")

# ---------------- NOTAS ANUAIS ----------------
elif menu == "Notas Anuais":
    st.header("Lançamento de Notas Anuais (página 1 do histórico)")

    alunos = conn.execute("SELECT * FROM alunos ORDER BY nome").fetchall()
    if not alunos:
        st.warning("Cadastre um aluno primeiro.")
    else:
        aluno_map = {a["nome"]: a["id"] for a in alunos}
        nome_sel = st.selectbox("Selecione o aluno", list(aluno_map.keys()))
        aluno_id = aluno_map[nome_sel]
        ano_serie = st.selectbox("Ano/Série", [1, 2, 3, 4, 5])

        discs = conn.execute(
            "SELECT * FROM disciplinas WHERE ano_inicio<=? AND ano_fim>=? ORDER BY ordem, nome",
            (ano_serie, ano_serie)).fetchall()

        st.caption("💡 Marque 'Dispensado' para aparecer 'I' na célula, ou deixe a Nota/Conceito em branco para '---'")

        with st.form("form_notas_anuais"):
            valores = {}
            for d in discs:
                existente = conn.execute(
                    "SELECT * FROM notas_anuais WHERE aluno_id=? AND disciplina_id=? AND ano_serie=?",
                    (aluno_id, d["id"], ano_serie)).fetchone()
                v_atual = existente["valor"] if existente else ""
                ch_atual = existente["ch"] if existente else d["ch_padrao"]
                disp_atual = bool(existente["dispensado"]) if existente else False

                c1, c2, c3, c4 = st.columns([3, 2, 2, 2])
                c1.write(d["nome"])
                valor = c2.text_input("Nota/Conceito", value=v_atual, key=f"val_{d['id']}", label_visibility="collapsed")
                ch = c3.number_input("CH", value=ch_atual, key=f"ch_{d['id']}", label_visibility="collapsed")
                disp = c4.checkbox("Dispensado (I)", value=disp_atual, key=f"disp_{d['id']}")
                valores[d["id"]] = (valor, ch, disp)

            if st.form_submit_button("Salvar Notas"):
                for disc_id, (valor, ch, disp) in valores.items():
                    existente = conn.execute(
                        "SELECT id FROM notas_anuais WHERE aluno_id=? AND disciplina_id=? AND ano_serie=?",
                        (aluno_id, disc_id, ano_serie)).fetchone()
                    if existente:
                        conn.execute("UPDATE notas_anuais SET valor=?, ch=?, dispensado=? WHERE id=?",
                                     (valor, ch, int(disp), existente["id"]))
                    else:
                        conn.execute(
                            "INSERT INTO notas_anuais (aluno_id, disciplina_id, ano_serie, valor, ch, dispensado) "
                            "VALUES (?,?,?,?,?,?)",
                            (aluno_id, disc_id, ano_serie, valor, ch, int(disp)))
                conn.commit()
                st.success("Notas anuais salvas!")

# ---------------- NOTAS BIMESTRAIS ----------------
elif menu == "Notas Bimestrais":
    st.header("Lançamento de Notas Bimestrais (verso do histórico)")

    alunos = conn.execute("SELECT * FROM alunos ORDER BY nome").fetchall()
    if not alunos:
        st.warning("Cadastre um aluno primeiro.")
    else:
        aluno_map = {a["nome"]: a["id"] for a in alunos}
        nome_sel = st.selectbox("Selecione o aluno", list(aluno_map.keys()))
        aluno_id = aluno_map[nome_sel]
        aluno = conn.execute("SELECT * FROM alunos WHERE id=?", (aluno_id,)).fetchone()

        ano_atual_bim = int(aluno["ano_serie_atual"] or 1)
        st.caption(f"Disciplinas referentes ao {ano_atual_bim}º ano (ano/série atual do aluno)")

        discs = conn.execute(
            "SELECT * FROM disciplinas WHERE ano_inicio<=? AND ano_fim>=? ORDER BY ordem, nome",
            (ano_atual_bim, ano_atual_bim)).fetchall()

        with st.form("form_notas_bim"):
            valores = {}
            for d in discs:
                existente = conn.execute(
                    "SELECT * FROM notas_bimestrais WHERE aluno_id=? AND disciplina_id=?",
                    (aluno_id, d["id"])).fetchone()
                b1 = existente["bim1"] if existente else ""
                b2 = existente["bim2"] if existente else ""
                b3 = existente["bim3"] if existente else ""
                b4 = existente["bim4"] if existente else ""
                ch_atual = existente["ch"] if existente else d["ch_padrao"]
                falt_atual = existente["faltas"] if existente and existente["faltas"] is not None else 0

                st.write(f"**{d['nome']}**")
                c1, c2, c3, c4, c5, c6 = st.columns(6)
                v1 = c1.text_input("1ºBIM", value=b1, key=f"b1_{d['id']}", label_visibility="collapsed")
                v2 = c2.text_input("2ºBIM", value=b2, key=f"b2_{d['id']}", label_visibility="collapsed")
                v3 = c3.text_input("3ºBIM", value=b3, key=f"b3_{d['id']}", label_visibility="collapsed")
                v4 = c4.text_input("4ºBIM", value=b4, key=f"b4_{d['id']}", label_visibility="collapsed")
                ch = c5.number_input("CH", value=ch_atual, key=f"chb_{d['id']}", label_visibility="collapsed")
                falt = c6.number_input("Faltas", value=falt_atual, min_value=0, key=f"falt_{d['id']}", label_visibility="collapsed")
                valores[d["id"]] = (v1, v2, v3, v4, ch, falt)

            if st.form_submit_button("Salvar Notas Bimestrais"):
                for disc_id, (v1, v2, v3, v4, ch, falt) in valores.items():
                    existente = conn.execute(
                        "SELECT id FROM notas_bimestrais WHERE aluno_id=? AND disciplina_id=?",
                        (aluno_id, disc_id)).fetchone()
                    if existente:
                        conn.execute("""
                            UPDATE notas_bimestrais SET bim1=?, bim2=?, bim3=?, bim4=?, ch=?, faltas=?
                            WHERE id=?
                        """, (v1, v2, v3, v4, ch, falt, existente["id"]))
                    else:
                        conn.execute("""
                            INSERT INTO notas_bimestrais (aluno_id, disciplina_id, bim1, bim2, bim3, bim4, ch, faltas)
                            VALUES (?,?,?,?,?,?,?,?)
                        """, (aluno_id, disc_id, v1, v2, v3, v4, ch, falt))
                conn.commit()
                st.success("Notas bimestrais salvas!")

# ---------------- TRANSFERÊNCIAS ----------------
elif menu == "Transferências":
    st.header("Estudos Realizados em Outros Estabelecimentos")
    st.caption("Preencha SOMENTE se o aluno cursou algum ano em OUTRA escola (antes de vir para a Portinari). "
               "Se o aluno sempre estudou aqui na Escola Portinari, deixe TODOS os campos abaixo em branco — "
               "o histórico já preenche automaticamente com os dados da Portinari.")

    alunos = conn.execute("SELECT * FROM alunos ORDER BY nome").fetchall()
    if not alunos:
        st.warning("Cadastre um aluno primeiro.")
    else:
        aluno_map = {a["nome"]: a["id"] for a in alunos}
        nome_sel = st.selectbox("Selecione o aluno", list(aluno_map.keys()))
        aluno_id = aluno_map[nome_sel]

        with st.form("form_transf"):
            st.markdown("**Preencha apenas as linhas correspondentes aos anos cursados fora da Portinari:**")
            valores = {}
            for ano_lbl in ["1º ANO", "2º ANO", "3º ANO", "4º ANO", "5º ANO"]:
                existente = conn.execute(
                    "SELECT * FROM transferencias WHERE aluno_id=? AND ano_serie=?",
                    (aluno_id, ano_lbl)).fetchone()
                st.write(f"**{ano_lbl}**")
                c1, c2, c3, c4 = st.columns([3, 1, 2, 1])
                estab = c1.text_input("Nome do Estabelecimento anterior (deixe em branco se foi na Portinari)",
                                       value=existente["estabelecimento"] if existente else "",
                                       key=f"estab_{ano_lbl}")
                ano = c2.text_input("Ano letivo (ex: 2022)", value=existente["ano"] if existente else "",
                                     key=f"anotr_{ano_lbl}")
                mun = c3.text_input("Município da escola", value=existente["municipio"] if existente else "",
                                     key=f"mun_{ano_lbl}")
                est = c4.text_input("UF", value=existente["estado"] if existente else "",
                                     key=f"est_{ano_lbl}", max_chars=2)
                valores[ano_lbl] = (estab, ano, mun, est)
                st.divider()

            if st.form_submit_button("Salvar"):
                for ano_lbl, (estab, ano, mun, est) in valores.items():
                    existente = conn.execute(
                        "SELECT id FROM transferencias WHERE aluno_id=? AND ano_serie=?",
                        (aluno_id, ano_lbl)).fetchone()
                    if estab.strip():
                        if existente:
                            conn.execute("""
                                UPDATE transferencias SET estabelecimento=?, ano=?, municipio=?, estado=?
                                WHERE id=?
                            """, (estab, ano, mun, est, existente["id"]))
                        else:
                            conn.execute("""
                                INSERT INTO transferencias (aluno_id, ano_serie, estabelecimento, ano, municipio, estado)
                                VALUES (?,?,?,?,?,?)
                            """, (aluno_id, ano_lbl, estab, ano, mun, est))
                    elif existente:
                        conn.execute("DELETE FROM transferencias WHERE id=?", (existente["id"],))
                conn.commit()
                st.success("Dados salvos!")

# ---------------- GERAR HISTÓRICO ----------------
elif menu == "Gerar Histórico":
    st.header("Gerar Histórico em PDF")

    alunos = conn.execute("SELECT * FROM alunos ORDER BY nome").fetchall()
    if not alunos:
        st.warning("Cadastre um aluno primeiro.")
    else:
        aluno_map = {a["nome"]: a["id"] for a in alunos}
        nome_sel = st.selectbox("Selecione o aluno", list(aluno_map.keys()))
        aluno_id = aluno_map[nome_sel]
        aluno = conn.execute("SELECT * FROM alunos WHERE id=?", (aluno_id,)).fetchone()
        escola = conn.execute("SELECT * FROM escola WHERE id=1").fetchone()
        disciplinas = conn.execute("SELECT * FROM disciplinas ORDER BY ordem, nome").fetchall()

        notas_anuais_rows = conn.execute("SELECT * FROM notas_anuais WHERE aluno_id=?", (aluno_id,)).fetchall()
        notas_anuais = {(n["disciplina_id"], n["ano_serie"]): n for n in notas_anuais_rows}

        notas_bim_rows = conn.execute("SELECT * FROM notas_bimestrais WHERE aluno_id=?", (aluno_id,)).fetchall()
        notas_bim = {n["disciplina_id"]: n for n in notas_bim_rows}

        transferencias = conn.execute("SELECT * FROM transferencias WHERE aluno_id=?", (aluno_id,)).fetchall()

        st.write(f"**Status atual:** {aluno['status']} - {int(aluno['ano_serie_atual'] or 1)}º ano")

        if st.button("📄 Gerar PDF"):
            pdf_bytes = gerar_pdf(aluno, escola, disciplinas, notas_anuais, notas_bim, transferencias)
            st.download_button(
                label="⬇️ Baixar Histórico em PDF",
                data=pdf_bytes,
                file_name=f"historico_{aluno['nome'].replace(' ', '_')}.pdf",
                mime="application/pdf"
            )

conn.close()
