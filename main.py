import sqlite3
from contextlib import contextmanager
from math import isfinite
from pathlib import Path

from colaborador import Colaborador
from financas import Financas

# -------------------------
# BENEFÍCIOS DISPONÍVEIS
# -------------------------

BENEFICIOS_DISPONIVEIS = list(
    Financas.VALOR_BENEFICIOS.items()
)

DB_PATH = Path(__file__).with_name("folha.db")

# -------------------------
# BANCO DE DADOS
# -------------------------

@contextmanager
def conectar():

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def criar_tabelas():

    with conectar() as conn:

        cursor = conn.cursor()

        # -------------------------
        # TABELA DE COLABORADORES
        # -------------------------

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS colaboradores (

                matricula INTEGER
                PRIMARY KEY AUTOINCREMENT,

                nome TEXT NOT NULL,

                cargo TEXT NOT NULL,

                salario REAL NOT NULL,

                dependentes INTEGER NOT NULL
            )
        """)

        # -------------------------
        # TABELA DE BENEFÍCIOS
        # -------------------------

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS beneficios (

                id INTEGER
                PRIMARY KEY AUTOINCREMENT,

                nome TEXT UNIQUE NOT NULL,

                valor REAL NOT NULL
            )
        """)

        # -------------------------
        # RELAÇÃO COLABORADOR X BENEFÍCIOS
        # -------------------------

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS colaborador_beneficios (

                colaborador_id INTEGER NOT NULL,

                beneficio_id INTEGER NOT NULL,

                FOREIGN KEY (colaborador_id)
                    REFERENCES colaboradores(matricula)
                    ON DELETE CASCADE,

                FOREIGN KEY (beneficio_id)
                    REFERENCES beneficios(id)
                    ON DELETE CASCADE,

                UNIQUE (colaborador_id, beneficio_id)
            )
        """)

        # Remove vínculos duplicados de bancos criados por versões anteriores.
        cursor.execute("""
            DELETE FROM colaborador_beneficios
            WHERE colaborador_id IS NULL
                OR beneficio_id IS NULL
                OR NOT EXISTS (
                    SELECT 1
                    FROM colaboradores
                    WHERE matricula = colaborador_id
                )
                OR NOT EXISTS (
                    SELECT 1
                    FROM beneficios
                    WHERE id = beneficio_id
                )
        """)

        cursor.execute("""
            DELETE FROM colaborador_beneficios
            WHERE rowid NOT IN (
                SELECT MIN(rowid)
                FROM colaborador_beneficios
                GROUP BY colaborador_id, beneficio_id
            )
        """)

        cursor.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS
                idx_colaborador_beneficio_unico
            ON colaborador_beneficios (
                colaborador_id,
                beneficio_id
            )
        """)

        # -------------------------
        # INSERIR BENEFÍCIOS PADRÃO
        # -------------------------

        cursor.executemany("""
            INSERT INTO beneficios (
                nome,
                valor
            )
            VALUES (?, ?)
            ON CONFLICT(nome) DO UPDATE
            SET valor = excluded.valor
        """, BENEFICIOS_DISPONIVEIS)

# -------------------------
# CRUD
# -------------------------

def salvar_colaborador(colaborador):

    with conectar() as conn:

        cursor = conn.cursor()

        # -------------------------
        # SALVAR COLABORADOR
        # -------------------------

        cursor.execute("""
            INSERT INTO colaboradores (

                nome,
                cargo,
                salario,
                dependentes

            )
            VALUES (?, ?, ?, ?)
        """, (

            colaborador.nome,
            colaborador.cargo,
            colaborador.salario,
            colaborador.dependentes
        ))

        colaborador_id = cursor.lastrowid

        # -------------------------
        # SALVAR BENEFÍCIOS
        # -------------------------

        for beneficio_nome in colaborador.beneficios:

            cursor.execute("""
                SELECT id
                FROM beneficios
                WHERE nome = ?
            """, (beneficio_nome,))

            resultado = cursor.fetchone()

            if resultado:

                beneficio_id = resultado[0]

                cursor.execute("""
                    INSERT OR IGNORE INTO colaborador_beneficios (

                        colaborador_id,
                        beneficio_id

                    )
                    VALUES (?, ?)
                """, (

                    colaborador_id,
                    beneficio_id
                ))

def carregar_colaboradores():

    with conectar() as conn:

        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                matricula,
                nome,
                cargo,
                salario,
                dependentes
            FROM colaboradores
            ORDER BY matricula
        """)

        rows = cursor.fetchall()

        cursor.execute("""
            SELECT
                cb.colaborador_id,
                b.nome
            FROM colaborador_beneficios cb
            INNER JOIN beneficios b
                ON b.id = cb.beneficio_id
            ORDER BY cb.colaborador_id, b.id
        """)

        beneficios_por_colaborador = {}

        for colaborador_id, beneficio_nome in cursor.fetchall():
            beneficios_por_colaborador.setdefault(
                colaborador_id,
                []
            ).append(beneficio_nome)

        colaboradores = []

        for r in rows:

            colaborador_id = r[0]

            colaboradores.append(

                Colaborador(

                    nome=r[1],
                    cargo=r[2],
                    salario=r[3],
                    matricula=r[0],
                    dependentes=r[4],
                    beneficios=beneficios_por_colaborador.get(
                        colaborador_id,
                        []
                    )
                )
            )

        return colaboradores

# -------------------------
# INTERFACE
# -------------------------

def escolher_beneficios():

    print("\nEscolha os benefícios:")
    print("(separados por vírgula)")

    for i, beneficio in enumerate(
        BENEFICIOS_DISPONIVEIS,
        start=1
    ):

        print(f"{i} - {beneficio[0]}")

    escolha = input(
        "Digite os números desejados: "
    )

    beneficios_escolhidos = []
    indices_adicionados = set()

    if escolha:

        indices = escolha.split(",")

        for i in indices:

            i = i.strip()

            if (
                i.isdigit()
                and 1 <= int(i) <= len(BENEFICIOS_DISPONIVEIS)
            ):

                indice = int(i) - 1

                if indice not in indices_adicionados:
                    beneficios_escolhidos.append(
                        BENEFICIOS_DISPONIVEIS[indice][0]
                    )
                    indices_adicionados.add(indice)

            else:
                print(f"Índice inválido: {i}")

    return beneficios_escolhidos

def cadastrar():

    print("\n=== CADASTRO DE COLABORADOR ===")

    nome = input("Nome: ").strip()

    cargo = input("Cargo: ").strip()

    if not nome:

        print("Nome inválido.")
        return

    if not cargo:

        print("Cargo inválido.")
        return

    try:

        salario = float(
            input("Salário: R$ ")
            .strip()
            .replace(",", ".")
        )

        dependentes = int(
            input("Número de dependentes: ")
        )

        if not isfinite(salario) or salario < 0:

            print("Salário inválido.")
            return

        if dependentes < 0:

            print("Número de dependentes inválido.")
            return

    except ValueError:

        print("Erro nos valores digitados.")
        return

    beneficios = escolher_beneficios()

    colaborador = Colaborador(

        nome=nome,
        cargo=cargo,
        salario=salario,
        matricula=0,
        dependentes=dependentes,
        beneficios=beneficios
    )

    salvar_colaborador(colaborador)

    print(
        "\nColaborador cadastrado com sucesso!"
    )

def listar():

    print("\n=== LISTA DE COLABORADORES ===")

    colaboradores = carregar_colaboradores()

    if not colaboradores:

        print("Nenhum colaborador cadastrado.")
        return

    for i, colaborador in enumerate(
        colaboradores,
        start=1
    ):

        print(f"{i} - {colaborador}")

def gerar_holerite():

    colaboradores = carregar_colaboradores()

    if not colaboradores:

        print("Nenhum colaborador cadastrado.")
        return

    listar()

    try:

        numero = int(
            input(
                "\nDigite o número do colaborador: "
            )
        )

        if not 1 <= numero <= len(colaboradores):
            raise IndexError

        colaborador = colaboradores[numero - 1]

    except (ValueError, IndexError):

        print("Índice inválido.")
        return

    financas = Financas(colaborador)

    print(
        financas.gerar_holerite()
    )

# -------------------------
# MENU
# -------------------------

def menu():

    criar_tabelas()

    while True:

        print("\n===== SISTEMA DE FOLHA DE PAGAMENTO =====")

        print("1 - Cadastrar colaborador")

        print("2 - Listar colaboradores")

        print("3 - Gerar holerite")

        print("0 - Sair")

        opcao = input("\nEscolha: ")

        if opcao == "1":

            cadastrar()

        elif opcao == "2":

            listar()

        elif opcao == "3":

            gerar_holerite()

        elif opcao == "0":

            print("\nEncerrando sistema...")
            break

        else:

            print("Opção inválida.")

# -------------------------
# EXECUÇÃO
# -------------------------

if __name__ == "__main__":
    menu()
