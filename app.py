"""
Gerador de Histórico Escolar - Escola Portinari
================================================
MVP em Streamlit + SQLite + FPDF2 (100% gratuito, deploy no Streamlit Community Cloud)

COMO RODAR LOCALMENTE:
    pip install streamlit fpdf2
    streamlit run app.py

COMO HOSPEDAR GRÁTIS:
    1. Suba este arquivo + um "requirements.txt" (com: streamlit / fpdf2) num repo no GitHub
    2. Entre em https://share.streamlit.io, conecte o repo e faça o deploy
    3. Pronto: fica com uma URL pública (ou você restringe por senha simples, ver TODO abaixo)

OBS: o banco é um arquivo SQLite (historico.db) salvo no próprio servidor.
No Streamlit Cloud gratuito, o disco pode ser resetado em redeploys/sleep.
Para produção real, recomendo depois migrar isso para Google Sheets API
(posso fazer esse upgrade quando você quiser).
"""

import streamlit as st
import sqlite3
from datetime import date
from fpdf import FPDF
import io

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
            ano_inicio INTEGER DEFAULT 1,  -- a partir de qual ano (1 a 5) ela é ofertada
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
            status TEXT DEFAULT 'Cursando',  -- 'Cursando' ou 'Concluido'
            ano_serie_atual TEXT,
            turno TEXT,
            ano_letivo TEXT,
            data_conclusao TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS notas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            aluno_id INTEGER,
            disciplina_id INTEGER,
            ano_serie INTEGER,  -- 1 a 5
            valor TEXT,         -- nota numérica OU conceito, livre
            ch INTEGER,
            FOREIGN KEY(aluno_id) REFERENCES alunos(id),
            FOREIGN KEY(disciplina_id) REFERENCES disciplinas(id)
        )
    """)
    conn.commit()

    # Dados padrão da escola (editáveis depois)
    cur.execute("SELECT COUNT(*) FROM escola")
    if cur.fetchone()[0] == 0:
        cur.execute("""
            INSERT INTO escola (id, nome, endereco, cgc, reconhecimento, diario_oficial,
                                 nome_diretora, aut_diretora, nome_secretario, aut_secretario)
            VALUES (1, 'ESCOLA PORTINARI',
                    'Rua Fernando Barcelos, 90 - Jardim Caraipe - Tx. de Freitas - BA',
                    '42.001.990/0001-22', '', '',
                    'Déborah O. Carvalho Nascimento', 'Aut. Nº 9061238/21',
                    'Reginaldo Alves Nascimento', 'Aut. Nº 906864/18')
        """)
        conn.commit()

    # Disciplinas padrão (baseadas no modelo enviado)
    cur.execute("SELECT COUNT(*) FROM disciplinas")
    if cur.fetchone()[0] == 0:
        padrao = [
            ("Português", 1, 360), ("Matemática", 1, 360), ("História", 1, 120),
            ("Geografia", 1, 120), ("Ciências (Iniciação)", 1, 120),
            ("Educação Física (Recreação)", 1, 80), ("Educação Artística", 1, 80),
            ("Ensino Religioso", 1, 40), ("Inglês", 1, 80), ("Literatura", 3, 80),
            ("Informática", 1, 40), ("Musicalização", 1, 40),
            ("Espanhol", 3, 40), ("Filosofia", 3, 40),
        ]
        for i, (nome, ano_ini, ch) in enumerate(padrao):
            cur.execute(
                "INSERT INTO disciplinas (nome, ano_inicio, ch_padrao, ordem) VALUES (?,?,?,?)",
                (nome, ano_ini, ch, i)
            )
        conn.commit()

    conn.close()


init_db()

# ----------------------------------------------------------------------
# PDF
# ----------------------------------------------------------------------

class HistoricoPDF(FPDF):
    def header(self):
        pass  # cabeçalho é montado manualmente por página


def gerar_pdf(aluno, escola, notas_por_disciplina, disciplinas):
    pdf = HistoricoPDF(orientation="L", unit="mm", format="A4")
    pdf.add_page()
    pdf.set_auto_page_break(auto=False)
    pdf.set_font("Helvetica", "B", 12)

    # Cabeçalho da escola
    pdf.cell(0, 6, escola["nome"], ln=1, align="C")
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(0, 5, "1º ao 5º ano do Ensino Fundamental em 9 anos - CGC " + escola["cgc"], ln=1, align="C")
    pdf.cell(0, 5, escola["endereco"], ln=1, align="C")
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 7, "HISTÓRICO ESCOLAR - ENSINO FUNDAMENTAL", ln=1, align="C")
    pdf.ln(2)

    # Dados do aluno
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 6, f"Nº: {aluno['numero_historico']}    Nome do Aluno: {aluno['nome']}", ln=1)
    pdf.cell(0, 6, f"Data de Nasc.: {aluno['data_nasc']}    Natural: {aluno['natural']}    "
                   f"UF: {aluno['uf']}    Nacionalidade: {aluno['nacionalidade']}", ln=1)
    pdf.cell(0, 6, f"Nome do Pai: {aluno['nome_pai']}", ln=1)
    pdf.cell(0, 6, f"Nome da Mãe: {aluno['nome_mae']}", ln=1)
    pdf.ln(3)

    # Tabela principal: disciplina x ano (1 a 5)
    anos = [1, 2, 3, 4, 5]
    col_disc = 70
    col_ano = (277 - col_disc) / (len(anos) * 2)  # nota + CH por ano

    pdf.set_font("Helvetica", "B", 8)
    pdf.cell(col_disc, 6, "DISCIPLINA", border=1, align="C")
    for ano in anos:
        pdf.cell(col_ano * 2, 6, f"{ano}º ANO", border=1, align="C")
    pdf.ln()
    pdf.cell(col_disc, 5, "", border=1)
    for ano in anos:
        pdf.cell(col_ano, 5, "N/C", border=1, align="C")
        pdf.cell(col_ano, 5, "CH", border=1, align="C")
    pdf.ln()

    pdf.set_font("Helvetica", "", 8)
    for disc in disciplinas:
        pdf.cell(col_disc, 6, disc["nome"], border=1)
        for ano in anos:
            if ano >= disc["ano_inicio"]:
                registro = notas_por_disciplina.get((disc["id"], ano))
                valor = registro["valor"] if registro else "---"
                ch = str(registro["ch"]) if registro else str(disc["ch_padrao"])
            else:
                valor, ch = "---", "---"
            pdf.cell(col_ano, 6, valor, border=1, align="C")
            pdf.cell(col_ano, 6, ch, border=1, align="C")
        pdf.ln()

    pdf.ln(5)

    # Status / certificado
    pdf.set_font("Helvetica", "B", 10)
    if aluno["status"] == "Concluido":
        pdf.cell(0, 6, "C E R T I F I C A D O", ln=1, align="C")
        pdf.set_font("Helvetica", "", 9)
        pdf.multi_cell(0, 6,
            f"Certificamos que {aluno['nome']} concluiu o Ensino Fundamental "
            f"no ano letivo de {aluno['ano_letivo']}, no turno {aluno['turno']}, "
            f"ano/série {aluno['ano_serie_atual']}, na forma das leis vigentes no País "
            f"e do Regimento Escolar. Data de conclusão: {aluno['data_conclusao']}.")
    else:
        pdf.cell(0, 6, "(ALUNO EM CURSO)", ln=1, align="C")
        pdf.set_font("Helvetica", "", 9)
        pdf.cell(0, 6, f"Situação atual: Cursando o {aluno['ano_serie_atual']}, "
                       f"turno {aluno['turno']}, ano letivo {aluno['ano_letivo']}.", ln=1)

    pdf.ln(15)

    # Assinaturas
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(130, 5, "_" * 40, align="C")
    pdf.cell(10, 5, "")
    pdf.cell(130, 5, "_" * 40, align="C", ln=1)
    pdf.cell(130, 5, f"{escola['nome_diretora']} - Diretora - {escola['aut_diretora']}", align="C")
    pdf.cell(10, 5, "")
    pdf.cell(130, 5, f"{escola['nome_secretario']} - Secretário - {escola['aut_secretario']}", align="C")

    return bytes(pdf.output())


# ----------------------------------------------------------------------
# INTERFACE STREAMLIT
# ----------------------------------------------------------------------

st.set_page_config(page_title="Histórico Escolar - Escola Portinari", layout="wide")
st.title("📄 Gerador de Histórico Escolar")

menu = st.sidebar.radio("Menu", ["Configurações", "Disciplinas", "Alunos", "Notas", "Gerar Histórico"])
conn = get_conn()

# ---------------- CONFIGURAÇÕES DA ESCOLA ----------------
if menu == "Configurações":
    st.header("Dados da Escola (editável)")
    escola = conn.execute("SELECT * FROM escola WHERE id=1").fetchone()

    with st.form("form_escola"):
        nome = st.text_input("Nome da escola", escola["nome"])
        endereco = st.text_input("Endereço", escola["endereco"])
        cgc = st.text_input("CGC/CNPJ", escola["cgc"])
        reconhecimento = st.text_input("Reconhecimento nº", escola["reconhecimento"])
        diario_oficial = st.text_input("Diário Oficial", escola["diario_oficial"])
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
        c1, c2, c3 = st.columns(3)
        nome = c1.text_input("Nome da disciplina")
        ano_inicio = c2.selectbox("A partir de qual ano é ofertada", [1, 2, 3, 4, 5])
        ch = c3.number_input("Carga horária padrão (anual)", min_value=0, value=80, step=10)
        if st.form_submit_button("Adicionar"):
            if nome.strip():
                conn.execute("INSERT INTO disciplinas (nome, ano_inicio, ch_padrao) VALUES (?,?,?)",
                             (nome.strip(), ano_inicio, ch))
                conn.commit()
                st.success(f"Disciplina '{nome}' adicionada!")

    st.subheader("Disciplinas cadastradas")
    discs = conn.execute("SELECT * FROM disciplinas ORDER BY ordem, nome").fetchall()
    for d in discs:
        c1, c2, c3, c4 = st.columns([3, 2, 2, 1])
        c1.write(d["nome"])
        c2.write(f"A partir do {d['ano_inicio']}º ano")
        c3.write(f"CH: {d['ch_padrao']}h")
        if c4.button("Excluir", key=f"del_disc_{d['id']}"):
            conn.execute("DELETE FROM disciplinas WHERE id=?", (d["id"],))
            conn.commit()
            st.rerun()

# ---------------- ALUNOS ----------------
elif menu == "Alunos":
    st.header("Cadastro de Alunos")

    with st.form("novo_aluno", clear_on_submit=True):
        c1, c2 = st.columns(2)
        numero_historico = c1.text_input("Nº do Histórico")
        nome = c2.text_input("Nome do Aluno")
        data_nasc = c1.text_input("Data de Nascimento (dd/mm/aaaa)")
        natural = c2.text_input("Natural de")
        uf = c1.text_input("UF", max_chars=2)
        nacionalidade = c2.text_input("Nacionalidade", value="Brasileira")
        nome_pai = c1.text_input("Nome do Pai")
        nome_mae = c2.text_input("Nome da Mãe")
        status = c1.selectbox("Status", ["Cursando", "Concluido"])
        ano_serie_atual = c2.text_input("Ano/Série atual")
        turno = c1.text_input("Turno")
        ano_letivo = c2.text_input("Ano letivo")
        data_conclusao = st.text_input("Data de conclusão (se concluído)")

        if st.form_submit_button("Cadastrar Aluno"):
            conn.execute("""
                INSERT INTO alunos (numero_historico, nome, data_nasc, natural, uf, nacionalidade,
                                     nome_pai, nome_mae, status, ano_serie_atual, turno, ano_letivo, data_conclusao)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
            """, (numero_historico, nome, data_nasc, natural, uf, nacionalidade,
                  nome_pai, nome_mae, status, ano_serie_atual, turno, ano_letivo, data_conclusao))
            conn.commit()
            st.success(f"Aluno {nome} cadastrado!")

    st.subheader("Alunos cadastrados")
    alunos = conn.execute("SELECT * FROM alunos ORDER BY nome").fetchall()
    for a in alunos:
        st.write(f"**{a['nome']}** - Nº {a['numero_historico']} - Status: {a['status']}")

# ---------------- NOTAS ----------------
elif menu == "Notas":
    st.header("Lançamento de Notas")

    alunos = conn.execute("SELECT * FROM alunos ORDER BY nome").fetchall()
    if not alunos:
        st.warning("Cadastre um aluno primeiro.")
    else:
        aluno_map = {a["nome"]: a["id"] for a in alunos}
        nome_sel = st.selectbox("Selecione o aluno", list(aluno_map.keys()))
        aluno_id = aluno_map[nome_sel]
        ano_serie = st.selectbox("Ano/Série", [1, 2, 3, 4, 5])

        discs = conn.execute("SELECT * FROM disciplinas WHERE ano_inicio<=? ORDER BY ordem, nome",
                              (ano_serie,)).fetchall()

        st.caption("💡 O campo 'Nota/Conceito' aceita número (ex: 8,5) ou texto (ex: Satisfatório)")

        with st.form("form_notas"):
            valores = {}
            for d in discs:
                existente = conn.execute(
                    "SELECT * FROM notas WHERE aluno_id=? AND disciplina_id=? AND ano_serie=?",
                    (aluno_id, d["id"], ano_serie)).fetchone()
                v_atual = existente["valor"] if existente else ""
                ch_atual = existente["ch"] if existente else d["ch_padrao"]

                c1, c2, c3 = st.columns([3, 2, 2])
                c1.write(d["nome"])
                valor = c2.text_input("Nota/Conceito", value=v_atual, key=f"val_{d['id']}", label_visibility="collapsed")
                ch = c3.number_input("CH", value=ch_atual, key=f"ch_{d['id']}", label_visibility="collapsed")
                valores[d["id"]] = (valor, ch)

            if st.form_submit_button("Salvar Notas"):
                for disc_id, (valor, ch) in valores.items():
                    existente = conn.execute(
                        "SELECT id FROM notas WHERE aluno_id=? AND disciplina_id=? AND ano_serie=?",
                        (aluno_id, disc_id, ano_serie)).fetchone()
                    if existente:
                        conn.execute("UPDATE notas SET valor=?, ch=? WHERE id=?", (valor, ch, existente["id"]))
                    else:
                        conn.execute(
                            "INSERT INTO notas (aluno_id, disciplina_id, ano_serie, valor, ch) VALUES (?,?,?,?,?)",
                            (aluno_id, disc_id, ano_serie, valor, ch))
                conn.commit()
                st.success("Notas salvas!")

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

        notas_rows = conn.execute("SELECT * FROM notas WHERE aluno_id=?", (aluno_id,)).fetchall()
        notas_por_disciplina = {(n["disciplina_id"], n["ano_serie"]): n for n in notas_rows}

        st.write(f"**Status atual:** {aluno['status']}")

        if st.button("📄 Gerar PDF"):
            pdf_bytes = gerar_pdf(aluno, escola, notas_por_disciplina, disciplinas)
            st.download_button(
                label="⬇️ Baixar Histórico em PDF",
                data=pdf_bytes,
                file_name=f"historico_{aluno['nome'].replace(' ', '_')}.pdf",
                mime="application/pdf"
            )

conn.close()
