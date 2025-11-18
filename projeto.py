import streamlit as st
import mysql.connector
import pandas as pd
import os
from typing import Optional
from PIL import Image

DB_HOST = "localhost"
DB_USER = "seu_usuario_mysql"
DB_PASSWORD = "sua_senha_mysql"
DB_DATABASE = "pokedex_db"

IMAGE_FOLDER = "imagens_pokemon"
os.makedirs(IMAGE_FOLDER, exist_ok=True)

@st.cache_resource(ttl=3600)
def init_connection():
    try:
        mydb = mysql.connector.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_DATABASE
        )
        return mydb
    except mysql.connector.Error as err:
        st.error(f"Erro ao conectar ao MySQL: {err}")
        return None
    
def execute_query(query: str, params: Optional[tuple] = None, fetch_data: bool = True):
    mydb = init_connection()
    if mydb is None:
        return None if fetch_data else False
    
    cursor = None
    try:
        cursor = mydb.cursor()
        cursor.execute(query, params)

        if fetch_data:
            data = cursor.fetchall()
            if data:
                columns = [col[0] for col in cursor.description]
                return pd.DataFrame(data, columns=columns)
            return pd.DataFrame()
        else:
            mydb.commit()
            return True
    except mysql.connector.Error as err:
        if mydb.is_connected():
            mydb.rollback()
        st.error(f"Erro na query: {err}")
        return None if fetch_data else False
    finally:
        if cursor:
            cursor.close()

def insert_treinador(nome, cidade):
    sql = "INSERT INTO treinadores (nome, cidade) VALUES (%s, %s)"
    return execute_query(sql, (nome, cidade), fetch_data=False)

def select_treinadores():
    sql = "SELECT id, nome, cidade FROM treinadores ORDER BY nome ASC"
    return execute_query(sql, fetch_data=True)

def insert_pokemons(nome,tipo1, tipo2, treinador_id, imagem_path):
    sql = """
        INSERT INTO pokemons (nome, tipo1, tipo2, treinador_id, imagem_path)
        VALUES (%s, %s, %s, %s, %s)
        """
    values = (nome, tipo1, tipo2, treinador_id, imagem_path)
    st.cache_data.clear()
    return execute_query(sql, values, fetch_data=False)

def select_pokemons():
    sql = """
        SELECT
            p.id, p.nome, p.tipo1, p.tipo2,
            t.nome AS treinador, t.cidade,
            p.imagem_path
        FROM pokemons p
        INNER JOIN treinadores t ON t.id = p.treinador_id
        ORDER BY p.id DESC
    """
    return execute_query(sql, fetch_data=True)

def formulario_treinador():
    st.subheader("Cdastro novo treinador")

    with st.form("form_treinador", clear_on_submit=True):
        nome = st.text_input("Nome do treinador")
        cidade = st.text_input("Cidade de origem")
        enviar = st.form_submit_button("Cadastrar Treinador")

        if enviar:
            if nome and cidade:
                if insert_treinador(nome.strip(), cidade.strip()):
                    st.success(f"Treinador {nome} cadastrado com sucesso")
            else:
                st.warning("Preencha todos os campos.")
        
def formulario_pokemon():
    st.subheader("cadastro novo pokemon")

    treinadores = select_treinadores()

    if treinadores.empty:
        st.warning("Nenhum treinador cadastrado ainda.")
        return
    
    tipos = [
        "normal", "fogo", "Àgua", "grama", "életrico", "gelo", "lutador",
        "venenoso", "terra", "voador", "psíquico", "inseto", "pedra",
        "fantasma", "dragão", "aço", "fada", "sombrio", "nenhum",
    ]

    with st.form("form_pokemon", clear_on_submit=True):
        nome = st.text_input("Nome do pokemon")

        col1, col2 = st.columns(2)
        with col1:
            tipo1 = st.selectbox("tipo principal", tipos[:-1])
        with col2:
            tipo2_sel = st.selectbox("tipo secundário", tipos)
            tipo2 = None if tipo2_sel == "nenhum" else tipo2_sel

        treinadorescolhido = st.selectbox(
            "treinador responsavel",
            treinadores["nome"].tolist()
        )
        imagem = st.file_uploader("Imagem do pokemon", type=["png", "jpg", "jpeg"])

        enviar = st.form_submit_button("Cadastrar pokemon")

        if enviar:
            if not nome or not treinadorescolhido:
                st.warning("preencha todos os campos obrigatorios.")
                return
            
            treinador_id = int(treinadores[treinadores["nome"] == treinadorescolhido]["id"].iloc[0])

            imagem_path = None
            if imagem:
                filename = f"{nome.lower()}_{treinador_id}.png"
                save_path = os.path.join(IMAGE_FOLDER, filename)
                with open(save_path, "wb") as f:
                    f.write(imagem.getbuffer())
                imagem_path = save_path

            if insert_pokemons(nome.capitalize(), tipo1, tipo2, treinador_id, imagem_path):
                st.success(f"pokemon {nome} cadastrado co sucesso")

    
def visualizar():
    st.subheader("pokedex completa")

    df = select_pokemons()

    if df.empty:
        st.info("Nenhum pokmon cadastrado ainda")
        return
    
    for _, row in df.iterrows():
        st.markdown(f"### {row['nome']}({row['tipo1']} / {row['tipo2'] if row['tipo2'] else '-'})")
        cols = st.columns([1, 2])

        with cols[0]:
            if row["imagem_path"] and os.path.exists(row["imagem_path"]):
                st.image(row["imagem_path"], width=150)
            else:
                st.write("Sem imagem")

        with cols[1]:
            st.write(f"***treinador:*** {row['treinador']}")
            st.write(f"**cidade:** {row['cidade']}")

        st.divider()

def main():
    st.set_page_config(layout="wide")
    st.title("pokedex complesta")

    tab1, tab2, tab3 = st.tabs([
        "treinadores",
        "cadastro de pokemon",
        "visualizar pokedex"
    ])

    with tab1:
        formulario_treinador()

    with tab2:
        formulario_pokemon()

    with tab3:
        visualizar()
if __name__ == "__main__":
    main()
