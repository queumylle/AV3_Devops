"""
Aplicação CRUD — Reservas de salas (Projeto 0).

Entidade principal: reserva de sala, com seis campos próprios: sala,
responsável, data, horário de início, horário de fim e status.
Mantém as quatro operações de CRUD e o /healthz.
"""

import logging
from datetime import date, time

from flask import Flask, abort, jsonify, redirect, render_template, request, url_for

import db

app = Flask(__name__)
app.logger.setLevel(logging.INFO)

STATUS = ["pendente", "confirmada", "cancelada"]


def ler_formulario():
    sala = request.form.get("sala", "").strip()
    responsavel = request.form.get("responsavel", "").strip()
    status = request.form.get("status", "pendente")
    if not sala:
        abort(400, "A sala é obrigatória.")
    if not responsavel:
        abort(400, "O responsável é obrigatório.")
    if status not in STATUS:
        abort(400, "Status inválido.")
    try:
        data_reserva = date.fromisoformat(request.form.get("data_reserva", ""))
        horario_inicio = time.fromisoformat(request.form.get("horario_inicio", ""))
        horario_fim = time.fromisoformat(request.form.get("horario_fim", ""))
    except ValueError:
        abort(400, "Data ou horário inválido.")
    if horario_fim <= horario_inicio:
        abort(400, "O horário de fim deve ser depois do início.")
    return sala, responsavel, data_reserva, horario_inicio, horario_fim, status


@app.before_request
def preparar_banco():
    # O health check testa o banco por conta própria e não pode falhar aqui.
    if request.path != "/healthz":
        db.ensure_schema()


@app.route("/")
def index():
    return render_template("index.html", itens=db.listar(), status=STATUS)


@app.route("/itens", methods=["POST"])
def criar():
    db.criar(*ler_formulario())
    return redirect(url_for("index"))


@app.route("/itens/<int:item_id>/editar")
def editar(item_id):
    item = db.buscar(item_id)
    if item is None:
        abort(404)
    return render_template("editar.html", item=item, status=STATUS)


@app.route("/itens/<int:item_id>", methods=["POST"])
def atualizar(item_id):
    if not db.atualizar(item_id, *ler_formulario()):
        abort(404)
    return redirect(url_for("index"))


@app.route("/itens/<int:item_id>/excluir", methods=["POST"])
def excluir(item_id):
    if not db.excluir(item_id):
        abort(404)
    return redirect(url_for("index"))


@app.route("/api/itens")
def api_itens():
    return jsonify(
        [
            {
                "id": i["id"],
                "sala": i["sala"],
                "responsavel": i["responsavel"],
                "data_reserva": i["data_reserva"].isoformat(),
                "horario_inicio": i["horario_inicio"].strftime("%H:%M"),
                "horario_fim": i["horario_fim"].strftime("%H:%M"),
                "status": i["status"],
                "criado_em": i["criado_em"].isoformat(),
            }
            for i in db.listar()
        ]
    )


@app.route("/healthz")
def healthz():
    """200 com o banco ativo, 503 sem conexão. Usado pelo pipeline e pelo Render."""
    try:
        db.ping()
        return jsonify({"status": "ok"}), 200
    except Exception as exc:  # noqa: BLE001
        app.logger.warning("Health check falhou: %s", exc)
        return jsonify({"status": "erro", "detalhe": "banco indisponível"}), 503


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
