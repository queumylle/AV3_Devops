"""Acesso ao PostgreSQL da Aiven. Toda a lógica de SQL fica aqui."""

import os

import psycopg2
from psycopg2.extras import RealDictCursor

_schema_ready = False

COLUNAS = "id, sala, responsavel, data_reserva, horario_inicio, horario_fim, status, criado_em"


def get_connection():
    """Abre uma conexão nova. A URI vem da variável de ambiente AIVEN_DB_URL."""
    url = os.environ.get("AIVEN_DB_URL")
    if not url:
        raise RuntimeError("AIVEN_DB_URL não configurada")
    return psycopg2.connect(url, cursor_factory=RealDictCursor, connect_timeout=10)


def ensure_schema():
    """Cria a tabela na primeira vez que o app é usado."""
    global _schema_ready
    if _schema_ready:
        return
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS reservas (
                    id             SERIAL PRIMARY KEY,
                    sala           TEXT NOT NULL,
                    responsavel    TEXT NOT NULL,
                    data_reserva   DATE NOT NULL,
                    horario_inicio TIME NOT NULL,
                    horario_fim    TIME NOT NULL,
                    status         TEXT NOT NULL DEFAULT 'pendente',
                    criado_em      TIMESTAMPTZ NOT NULL DEFAULT now()
                );
                """
            )
    _schema_ready = True


def listar():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"SELECT {COLUNAS} FROM reservas "
                "ORDER BY data_reserva, horario_inicio, id;"
            )
            return cur.fetchall()


def buscar(item_id):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(f"SELECT {COLUNAS} FROM reservas WHERE id = %s;", (item_id,))
            return cur.fetchone()


def criar(sala, responsavel, data_reserva, horario_inicio, horario_fim, status):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO reservas "
                "(sala, responsavel, data_reserva, horario_inicio, horario_fim, status) "
                "VALUES (%s, %s, %s, %s, %s, %s) RETURNING id;",
                (sala, responsavel, data_reserva, horario_inicio, horario_fim, status),
            )
            return cur.fetchone()["id"]


def atualizar(item_id, sala, responsavel, data_reserva, horario_inicio, horario_fim, status):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE reservas SET sala = %s, responsavel = %s, data_reserva = %s, "
                "horario_inicio = %s, horario_fim = %s, status = %s WHERE id = %s;",
                (sala, responsavel, data_reserva, horario_inicio, horario_fim, status, item_id),
            )
            return cur.rowcount > 0


def excluir(item_id):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM reservas WHERE id = %s;", (item_id,))
            return cur.rowcount > 0


def ping():
    """Usado pelo /healthz: levanta exceção se o banco não responde."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1;")
