import os
import sqlite3
from datetime import datetime
from contextlib import contextmanager
DB_PATH = os.path.join(os.getenv("RAILWAY_VOLUME_MOUNT_PATH", "."), "financas.db")


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_conn() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS transacoes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                tipo TEXT NOT NULL CHECK(tipo IN ('gasto', 'receita')),
                valor REAL NOT NULL,
                categoria TEXT NOT NULL,
                descricao TEXT,
                data TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS orcamentos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                categoria TEXT NOT NULL,
                limite REAL NOT NULL,
                mes TEXT NOT NULL,
                UNIQUE(user_id, categoria, mes)
            );
        """)


def adicionar_transacao(user_id: int, tipo: str, valor: float, categoria: str, descricao: str, data: str = None):
    data = data or datetime.now().strftime("%Y-%m-%d")
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO transacoes (user_id, tipo, valor, categoria, descricao, data) VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, tipo, valor, categoria, descricao, data)
        )


def listar_transacoes(user_id: int, mes: str = None, tipo: str = None):
    query = "SELECT * FROM transacoes WHERE user_id = ?"
    params = [user_id]
    if mes:
        query += " AND strftime('%Y-%m', data) = ?"
        params.append(mes)
    if tipo:
        query += " AND tipo = ?"
        params.append(tipo)
    query += " ORDER BY data DESC"
    with get_conn() as conn:
        return [dict(r) for r in conn.execute(query, params).fetchall()]


def resumo_por_categoria(user_id: int, mes: str):
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT categoria, tipo, SUM(valor) as total
            FROM transacoes
            WHERE user_id = ? AND strftime('%Y-%m', data) = ?
            GROUP BY categoria, tipo
            ORDER BY total DESC
        """, (user_id, mes)).fetchall()
        return [dict(r) for r in rows]


def saldo_mes(user_id: int, mes: str):
    with get_conn() as conn:
        row = conn.execute("""
            SELECT
                COALESCE(SUM(CASE WHEN tipo='receita' THEN valor ELSE 0 END), 0) as receitas,
                COALESCE(SUM(CASE WHEN tipo='gasto' THEN valor ELSE 0 END), 0) as gastos
            FROM transacoes
            WHERE user_id = ? AND strftime('%Y-%m', data) = ?
        """, (user_id, mes)).fetchone()
        return dict(row)


def definir_orcamento(user_id: int, categoria: str, limite: float, mes: str):
    with get_conn() as conn:
        conn.execute("""
            INSERT INTO orcamentos (user_id, categoria, limite, mes)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id, categoria, mes) DO UPDATE SET limite = excluded.limite
        """, (user_id, categoria, limite, mes))


def verificar_orcamentos(user_id: int, mes: str):
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT o.categoria, o.limite,
                   COALESCE(SUM(t.valor), 0) as gasto_atual
            FROM orcamentos o
            LEFT JOIN transacoes t
                ON t.user_id = o.user_id
                AND t.categoria = o.categoria
                AND strftime('%Y-%m', t.data) = o.mes
                AND t.tipo = 'gasto'
            WHERE o.user_id = ? AND o.mes = ?
            GROUP BY o.categoria, o.limite
        """, (user_id, mes)).fetchall()
        return [dict(r) for r in rows]


def ultimas_transacoes(user_id: int, n: int = 5):
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT * FROM transacoes WHERE user_id = ?
            ORDER BY id DESC LIMIT ?
        """, (user_id, n)).fetchall()
        return [dict(r) for r in rows]


def deletar_transacao(user_id: int, transacao_id: int) -> bool:
    with get_conn() as conn:
        cur = conn.execute(
            "DELETE FROM transacoes WHERE id = ? AND user_id = ?",
            (transacao_id, user_id)
        )
        return cur.rowcount > 0
