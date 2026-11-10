from flask import Flask, render_template, request, redirect, session, jsonify, flash
from datetime import date, datetime
import mysql.connector
from models import Pessoa, Paciente, Profissional
HORARIOS_ATENDIMENTO = ["08:00", "09:00", "10:00", "11:00", "12:00", "13:00", "14:00", "15:00", "16:00"]

# Uma consulta "Agendada" vira "Expirada" quando passam estes minutos do horário marcado
MINUTOS_TOLERANCIA = 60

DIAS_SEMANA = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]

conexao = mysql.connector.connect(
    host="localhost",
    user="root",
    password="Mavitoria12@",
    database="medconnect"
)
cursor = conexao.cursor()
if conexao.is_connected():
    print("Conexão com o MySQL realizada com sucesso!")

app=Flask(__name__)
app.secret_key = "medconnect_chave_secreta_123"

@app.before_request
def expirar_consultas_vencidas():

    if request.endpoint == "static":
        return

    cursor = conexao.cursor(buffered=True)

    cursor.execute("""
        UPDATE consultas
        SET status = 'Expirada'
        WHERE status = 'Agendada'
        AND TIMESTAMP(data_consulta, horario) < NOW() - INTERVAL %s MINUTE
    """, (MINUTOS_TOLERANCIA,))

    cursor.execute("""
        UPDATE fila
        INNER JOIN consultas ON fila.id_consulta = consultas.id
        SET fila.atendido = 1
        WHERE consultas.status = 'Expirada' AND fila.atendido = 0
    """)

    conexao.commit()
    cursor.close()

@app.route("/")
def inicio():
    return render_template("index.html")

@app.route("/escolha")
def escolha():
    return render_template("escolha.html")

def texto_dos_dias(numeros):
    nomes = [DIAS_SEMANA[n] for n in sorted(numeros)]
    if len(nomes) <= 2:
        return " e ".join(nomes)
    return ", ".join(nomes[:-1]) + " e " + nomes[-1]


def listar_postos_com_dias():
    cursor = conexao.cursor(dictionary=True, buffered=True)
    cursor.execute("SELECT id, nome, endereco FROM postos ORDER BY nome")
    postos = cursor.fetchall()

    for p in postos:
        cursor.execute(
            "SELECT dia_semana FROM posto_dias WHERE id_posto = %s ORDER BY dia_semana",
            (p["id"],)
        )
        p["dias"] = [linha["dia_semana"] for linha in cursor.fetchall()]
        p["dias_texto"] = texto_dos_dias(p["dias"]) if p["dias"] else "dias não definidos"

    cursor.close()
    return postos



@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        senha = request.form["senha"]

        cursor = conexao.cursor(dictionary=True, buffered=True)

        sql = """
        SELECT * FROM pessoa
        WHERE email = %s AND senha = %s
        """

        cursor.execute(sql, (email, senha))

        usuario = cursor.fetchone()

        cursor.close()
        if usuario:

            session["id_pessoa"] = usuario["id"]
            session["nome"] = usuario["nome"]
            session["escolha"] = usuario["escolha"]

            if usuario["escolha"] == "Paciente":
                return redirect("/painel_paciente")

            elif usuario["escolha"] == "Profissional":
                cursor2 = conexao.cursor(buffered=True)
                cursor2.execute(
                    "UPDATE profissional SET disponivel = 1 WHERE id = %s",
                    (usuario["id"],)
                )
                conexao.commit()
                cursor2.close()

                return redirect("/painel_profissional")

        else:
            flash("E-mail ou senha inválidos.", "erro")
            return redirect("/login")

    return render_template("login.html")

@app.route("/encerrar_expediente")
def encerrar_expediente():

    id_pessoa = session.get("id_pessoa")

    cursor = conexao.cursor(buffered=True)
    cursor.execute(
        "UPDATE profissional SET disponivel = 0 WHERE id = %s",
        (id_pessoa,)
    )
    conexao.commit()
    cursor.close()

    session.clear()

    return redirect("/")



@app.route("/cadastro_paciente", methods=["GET", "POST"])
def cadastro_paciente():
    if request.method == "POST":
        nome = request.form["nome"]
        idade = request.form["idade"]
        cpf = request.form["cpf"].replace(".", "").replace("-", "")
        email = request.form["email"]
        sus = request.form["sus"]
        senha = request.form["senha"]
        confirmar_senha = request.form["confirmar_senha"]

        if senha != confirmar_senha:
            flash("As senhas não são iguais.", "erro")
            return redirect(request.path)

        cursor = conexao.cursor(buffered=True)

        try:
            paciente = Paciente(nome, idade, cpf, email, senha, sus)
            paciente.salvar(cursor)
            conexao.commit()
            cursor.close()
            flash("Conta criada com sucesso! Faça login para continuar.", "sucesso")
            return redirect("/login")

        except mysql.connector.errors.IntegrityError:
            conexao.rollback()
            cursor.close()
            flash("CPF, e-mail ou cartão SUS já cadastrado no sistema.", "erro")
            return redirect(request.path)

    return render_template("cadastro_paciente.html")

@app.route("/painel_paciente")
def painel_paciente():

    id_paciente = session.get("id_pessoa")

    cursor = conexao.cursor(dictionary=True, buffered=True)

    cursor.execute("""
        SELECT
            COALESCE(SUM(status = 'Agendada'), 0)   AS agendadas,
            COALESCE(SUM(status = 'Finalizada'), 0) AS realizadas
        FROM consultas
        WHERE id_paciente = %s
    """, (id_paciente,))
    totais = cursor.fetchone()

    cursor.execute("""
        SELECT consultas.data_consulta, consultas.horario,
               profissional.especialidade, pessoa.nome AS nome_profissional
        FROM consultas
        INNER JOIN profissional ON consultas.id_profissional = profissional.id
        INNER JOIN pessoa ON profissional.id = pessoa.id
        WHERE consultas.id_paciente = %s AND consultas.status = 'Agendada'
        ORDER BY consultas.data_consulta, consultas.horario
        LIMIT 3
    """, (id_paciente,))
    proximas = cursor.fetchall()

    cursor.close()

    for c in proximas:
        c["data_br"] = c["data_consulta"].strftime("%d/%m/%Y")
        segundos = int(c["horario"].total_seconds())
        c["hora_curta"] = f"{segundos // 3600:02d}:{(segundos % 3600) // 60:02d}"

    return render_template(
        "painel_paciente.html",
        proximas=proximas,
        agendadas=int(totais["agendadas"]),
        realizadas=int(totais["realizadas"])
    )

@app.route("/agendar", methods=["GET", "POST"])
def agendar():

    if request.method == "POST":

        id_paciente = session.get("id_pessoa")
        id_profissional = request.form["id_profissional"]
        id_posto = request.form["id_posto"]
        data_consulta = request.form["data_consulta"]
        horario = request.form["horario"]
        status = "Agendada"

        if data_consulta < date.today().isoformat():
            flash("Escolha uma data a partir de hoje.", "erro")
            return redirect("/agendar")

        if horario not in HORARIOS_ATENDIMENTO:
            flash("Escolha um horário dentro do expediente (08h às 17h).", "erro")
            return redirect("/agendar")

        cursor = conexao.cursor(buffered=True)

        # O profissional precisa atender no posto escolhido
        cursor.execute(
            "SELECT COUNT(*) FROM profissional_posto WHERE id_profissional = %s AND id_posto = %s",
            (id_profissional, id_posto)
        )
        if cursor.fetchone()[0] == 0:
            cursor.close()
            flash("Este profissional não atende no posto escolhido.", "erro")
            return redirect("/agendar")

        # O posto precisa funcionar no dia da semana escolhido
        dia_semana = date.fromisoformat(data_consulta).weekday()
        cursor.execute(
            "SELECT COUNT(*) FROM posto_dias WHERE id_posto = %s AND dia_semana = %s",
            (id_posto, dia_semana)
        )
        if cursor.fetchone()[0] == 0:
            cursor.close()
            flash("Este posto não atende no dia da semana escolhido.", "erro")
            return redirect("/agendar")

        # O horário precisa estar livre
        cursor.execute("""
            SELECT COUNT(*) FROM consultas
            WHERE id_profissional = %s AND data_consulta = %s
              AND horario = %s AND status = 'Agendada'
        """, (id_profissional, data_consulta, horario))

        if cursor.fetchone()[0] > 0:
            cursor.close()
            flash("Esse horário acabou de ser ocupado. Escolha outro.", "erro")
            return redirect("/agendar")

        cursor.execute("""
            INSERT INTO consultas
            (id_paciente, id_profissional, id_posto, data_consulta, horario, status)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (id_paciente, id_profissional, id_posto, data_consulta, horario, status))

        id_consulta = cursor.lastrowid

        cursor.execute(
            "SELECT COALESCE(MAX(numero_senha), 0) FROM fila WHERE id_profissional = %s",
            (id_profissional,)
        )
        numero_senha = cursor.fetchone()[0] + 1

        cursor.execute("""
            INSERT INTO fila (id_paciente, id_profissional, id_consulta, numero_senha, atendido)
            VALUES (%s, %s, %s, %s, 0)
        """, (id_paciente, id_profissional, id_consulta, numero_senha))

        conexao.commit()
        cursor.close()

        flash("Consulta agendada com sucesso!", "sucesso")
        return redirect("/painel_paciente")

    cursor = conexao.cursor(dictionary=True, buffered=True)
    cursor.execute("SELECT DISTINCT especialidade FROM profissional WHERE disponivel = 1")
    especialidades = cursor.fetchall()
    cursor.close()

    return render_template("agendar.html", especialidades=especialidades)

@app.route("/api/horarios_disponiveis")
def horarios_disponiveis():

    id_profissional = request.args.get("profissional")
    data = request.args.get("data")

    if not id_profissional or not data:
        return jsonify([])

    if data < date.today().isoformat():
        return jsonify([])

    cursor = conexao.cursor(buffered=True)
    cursor.execute("""
        SELECT horario
        FROM consultas
        WHERE id_profissional = %s AND data_consulta = %s AND status = 'Agendada'
    """, (id_profissional, data))

    ocupados = []
    for (horario,) in cursor.fetchall():
        segundos = int(horario.total_seconds())
        ocupados.append(f"{segundos // 3600:02d}:{(segundos % 3600) // 60:02d}")
    cursor.close()

    livres = [h for h in HORARIOS_ATENDIMENTO if h not in ocupados]

    # Se a data for hoje, tira os horários que já passaram
    if data == date.today().isoformat():
        agora = datetime.now().strftime("%H:%M")
        livres = [h for h in livres if h > agora]

    return jsonify(livres)
      
    
    
@app.route("/api/profissionais_por_especialidade")
def profissionais_por_especialidade():

    especialidade = request.args.get("especialidade")

    cursor = conexao.cursor(dictionary=True, buffered=True)
    cursor.execute("""
        SELECT profissional.id, pessoa.nome, profissional.especialidade
        FROM pessoa
        INNER JOIN profissional ON pessoa.id = profissional.id
        WHERE profissional.disponivel = 1
        AND profissional.especialidade = %s
    """, (especialidade,))

    profissionais = cursor.fetchall()
    cursor.close()

    return jsonify(profissionais)


@app.route("/api/postos_do_profissional")
def postos_do_profissional():

    id_profissional = request.args.get("profissional")

    cursor = conexao.cursor(dictionary=True, buffered=True)
    cursor.execute("""
        SELECT postos.id, postos.nome
        FROM profissional_posto
        INNER JOIN postos ON profissional_posto.id_posto = postos.id
        WHERE profissional_posto.id_profissional = %s
        ORDER BY postos.nome
    """, (id_profissional,))
    postos = cursor.fetchall()

    for p in postos:
        cursor.execute(
            "SELECT dia_semana FROM posto_dias WHERE id_posto = %s ORDER BY dia_semana",
            (p["id"],)
        )
        p["dias"] = [linha["dia_semana"] for linha in cursor.fetchall()]
        p["dias_texto"] = texto_dos_dias(p["dias"])

    cursor.close()
    return jsonify(postos)



@app.route("/api/horarios_disponiveis")
def horarios_disponiveis():

    id_profissional = request.args.get("profissional")
    id_posto = request.args.get("posto")
    data = request.args.get("data")

    if not id_profissional or not id_posto or not data:
        return jsonify([])

    try:
        dia_semana = date.fromisoformat(data).weekday()
    except ValueError:
        return jsonify([])

    if data < date.today().isoformat():
        return jsonify([])

    cursor = conexao.cursor(buffered=True)

    # O posto precisa funcionar neste dia da semana
    cursor.execute(
        "SELECT COUNT(*) FROM posto_dias WHERE id_posto = %s AND dia_semana = %s",
        (id_posto, dia_semana)
    )
    if cursor.fetchone()[0] == 0:
        cursor.close()
        return jsonify([])

    cursor.execute("""
        SELECT horario
        FROM consultas
        WHERE id_profissional = %s AND data_consulta = %s AND status = 'Agendada'
    """, (id_profissional, data))

    ocupados = []
    for (horario,) in cursor.fetchall():
        segundos = int(horario.total_seconds())
        ocupados.append(f"{segundos // 3600:02d}:{(segundos % 3600) // 60:02d}")
    cursor.close()

    livres = [h for h in HORARIOS_ATENDIMENTO if h not in ocupados]

    # Se a data for hoje, tira os horários que já passaram
    if data == date.today().isoformat():
        agora = datetime.now().strftime("%H:%M")
        livres = [h for h in livres if h > agora]

    return jsonify(livres)

@app.route("/consultas")
def consultas():

    status = request.args.get("status", "Agendada")
    if status not in ("Agendada", "Finalizada", "Cancelada", "Expirada"):
        status = "Agendada"

    cursor = conexao.cursor(dictionary=True, buffered=True)

    cursor.execute("""
        SELECT consultas.id, consultas.data_consulta, consultas.horario, consultas.status,
               profissional.especialidade, pessoa.nome AS nome_profissional,
               postos.nome AS nome_posto
        FROM consultas
        INNER JOIN profissional ON consultas.id_profissional = profissional.id
        INNER JOIN pessoa ON profissional.id = pessoa.id
        LEFT JOIN postos ON consultas.id_posto = postos.id
        WHERE consultas.id_paciente = %s AND consultas.status = %s
        ORDER BY consultas.data_consulta, consultas.horario
    """, (session.get("id_pessoa"), status))
    lista = cursor.fetchall()

    cursor.close()

    for c in lista:
        c["data_br"] = c["data_consulta"].strftime("%d/%m/%Y")
        segundos = int(c["horario"].total_seconds())
        c["hora_curta"] = f"{segundos // 3600:02d}:{(segundos % 3600) // 60:02d}"

    return render_template("consultas.html", consultas=lista, aba=status)

@app.route("/cancelar_consulta/<int:id_consulta>")
def cancelar_consulta(id_consulta):

    cursor = conexao.cursor(buffered=True)

    cursor.execute(
        "UPDATE consultas SET status = 'Cancelada' WHERE id = %s AND id_paciente = %s",
        (id_consulta, session.get("id_pessoa"))
    )

    if cursor.rowcount == 1:
        cursor.execute("DELETE FROM fila WHERE id_consulta = %s", (id_consulta,))
        flash("Consulta cancelada com sucesso.", "sucesso")

    conexao.commit()
    cursor.close()

    return redirect("/consultas")


@app.route("/fila")
def fila():

    id_paciente = session.get("id_pessoa")

    cursor = conexao.cursor(dictionary=True, buffered=True)

    # A consulta mais próxima do paciente que ainda está na fila
    cursor.execute("""
        SELECT
            fila.numero_senha,
            fila.id_profissional,
            consultas.data_consulta,
            consultas.horario
        FROM fila
        INNER JOIN consultas ON fila.id_consulta = consultas.id
        WHERE fila.id_paciente = %s AND fila.atendido = 0
        ORDER BY consultas.data_consulta, consultas.horario
        LIMIT 1
    """, (id_paciente,))

    minha_fila = cursor.fetchone()

    if not minha_fila:
        cursor.close()
        return render_template("fila.html", tem_consulta=False)

    # Quantas pessoas do mesmo médico, no mesmo dia, têm horário anterior ao meu
    cursor.execute("""
        SELECT COUNT(*) AS quantidade
        FROM fila
        INNER JOIN consultas ON fila.id_consulta = consultas.id
        WHERE fila.id_profissional = %s
        AND fila.atendido = 0
        AND consultas.data_consulta = %s
        AND consultas.horario < %s
    """, (minha_fila["id_profissional"], minha_fila["data_consulta"], minha_fila["horario"]))

    pessoas_na_frente = cursor.fetchone()["quantidade"]
    cursor.close()

    segundos = int(minha_fila["horario"].total_seconds())

    return render_template(
        "fila.html",
        tem_consulta=True,
        minha_senha=minha_fila["numero_senha"],
        pessoas_na_frente=pessoas_na_frente,
        tempo_estimado=pessoas_na_frente * 60,
        data_br=minha_fila["data_consulta"].strftime("%d/%m/%Y"),
        hora_curta=f"{segundos // 3600:02d}:{(segundos % 3600) // 60:02d}"
    )

@app.route("/postos")
def postos():
    return render_template("postos.html", postos=listar_postos_com_dias())

@app.route("/profissionais")
def profissionais_disponiveis():

    cursor = conexao.cursor(dictionary=True, buffered=True)

    cursor.execute("""
        SELECT pessoa.nome, profissional.especialidade,
               GROUP_CONCAT(postos.nome ORDER BY postos.nome SEPARATOR ', ') AS postos
        FROM pessoa
        INNER JOIN profissional ON pessoa.id = profissional.id
        LEFT JOIN profissional_posto ON profissional.id = profissional_posto.id_profissional
        LEFT JOIN postos ON profissional_posto.id_posto = postos.id
        WHERE profissional.disponivel = 1
        GROUP BY pessoa.id, pessoa.nome, profissional.especialidade
        ORDER BY pessoa.nome
    """)

    profissionais = cursor.fetchall()
    cursor.close()

    return render_template("profissionais.html", profissionais=profissionais)

@app.route("/cadastro_profissional", methods=["GET", "POST"])
def cadastro_profissional():
    if request.method == "POST":

        if request.form["codigo_acesso"] != "saude2026":
            flash("Código de acesso inválido. Procure a secretaria de saúde.", "erro")
            return redirect(request.path)

        nome = request.form["nome"]
        idade = int(request.form["idade"])
        cpf = request.form["cpf"].replace(".", "").replace("-", "")
        email = request.form["email"]
        senha = request.form["senha"]
        confirmar_senha = request.form["confirmar_senha"]
        especialidade = request.form["especialidade"]
        registro = request.form["registro"]
        ids_postos = request.form.getlist("postos")

        if senha != confirmar_senha:
            flash("As senhas não são iguais.", "erro")
            return redirect(request.path)

        if idade < 18:
            flash("O profissional deve ter 18 anos ou mais.", "erro")
            return redirect(request.path)

        if not ids_postos:
            flash("Marque pelo menos um posto onde você atende.", "erro")
            return redirect(request.path)

        cursor = conexao.cursor(buffered=True)

        # Os postos escolhidos não podem funcionar no mesmo dia da semana
        dias_usados = []
        for id_posto in ids_postos:
            cursor.execute("SELECT dia_semana FROM posto_dias WHERE id_posto = %s", (id_posto,))
            dias_usados += [linha[0] for linha in cursor.fetchall()]

        if len(dias_usados) != len(set(dias_usados)):
            cursor.close()
            flash("Os postos escolhidos funcionam no mesmo dia da semana. Escolha postos em dias diferentes.", "erro")
            return redirect(request.path)

        try:
            profissional = Profissional(nome, idade, cpf, email, senha, registro, especialidade)
            id_profissional = profissional.salvar(cursor)

            for id_posto in ids_postos:
                cursor.execute(
                    "INSERT INTO profissional_posto (id_profissional, id_posto) VALUES (%s, %s)",
                    (id_profissional, id_posto)
                )

            conexao.commit()
            cursor.close()
            flash("Conta criada com sucesso! Faça login para continuar.", "sucesso")
            return redirect("/login")

        except mysql.connector.errors.IntegrityError:
            conexao.rollback()
            cursor.close()
            flash("CPF, e-mail ou CRM já cadastrado no sistema.", "erro")
            return redirect(request.path)

    return render_template("cadastro_profissional.html", postos=listar_postos_com_dias())


@app.route("/painel_profissional")
def painel_profissional():

    id_profissional = session.get("id_pessoa")

    cursor = conexao.cursor(dictionary=True, buffered=True)

    cursor.execute("""
        SELECT COALESCE(SUM(status = 'Agendada'), 0) AS agendadas
        FROM consultas
        WHERE id_profissional = %s
    """, (id_profissional,))
    agendadas = int(cursor.fetchone()["agendadas"])

    cursor.execute(
        "SELECT COUNT(*) AS total FROM fila WHERE id_profissional = %s AND atendido = 0",
        (id_profissional,)
    )
    na_fila = cursor.fetchone()["total"]

    cursor.execute("SELECT disponivel FROM profissional WHERE id = %s", (id_profissional,))
    linha = cursor.fetchone()
    disponivel = bool(linha["disponivel"]) if linha else False

    cursor.execute("""
        SELECT consultas.data_consulta, consultas.horario, pessoa.nome AS nome_paciente
        FROM consultas
        INNER JOIN paciente ON consultas.id_paciente = paciente.id
        INNER JOIN pessoa ON paciente.id = pessoa.id
        WHERE consultas.id_profissional = %s AND consultas.status = 'Agendada'
        ORDER BY consultas.data_consulta, consultas.horario
        LIMIT 5
    """, (id_profissional,))
    proximas = cursor.fetchall()

    cursor.close()

    for c in proximas:
        c["data_br"] = c["data_consulta"].strftime("%d/%m/%Y")
        segundos = int(c["horario"].total_seconds())
        c["hora_curta"] = f"{segundos // 3600:02d}:{(segundos % 3600) // 60:02d}"

    return render_template(
        "painel_profissional.html",
        agendadas=agendadas,
        na_fila=na_fila,
        disponivel=disponivel,
        proximas=proximas
    )


@app.route("/consultas_agendadas")
def consultas_agendadas():

    cursor = conexao.cursor(dictionary=True, buffered=True)

    cursor.execute("""
        SELECT
            consultas.id,
            pessoa.nome,
            consultas.data_consulta,
            consultas.horario,
            profissional.especialidade,
            consultas.status
        FROM consultas
        INNER JOIN paciente ON consultas.id_paciente = paciente.id
        INNER JOIN pessoa ON paciente.id = pessoa.id
        INNER JOIN profissional ON consultas.id_profissional = profissional.id
        WHERE consultas.id_profissional = %s
        ORDER BY consultas.data_consulta, consultas.horario
    """, (session.get("id_pessoa"),))

    consultas = cursor.fetchall()
    cursor.close()

    return render_template("consultas_agendadas.html", consultas=consultas)
@app.route("/sair")
def sair():
    session.clear()
    return redirect("/")

@app.route("/finalizar_atendimento/<int:id_consulta>")
def finalizar_atendimento(id_consulta):

    cursor = conexao.cursor(buffered=True)

    cursor.execute(
        "UPDATE consultas SET status = 'Finalizada' WHERE id = %s AND id_profissional = %s",
        (id_consulta, session.get("id_pessoa"))
    )

    if cursor.rowcount == 1:
        cursor.execute("UPDATE fila SET atendido = 1 WHERE id_consulta = %s", (id_consulta,))
        flash("Atendimento finalizado.", "sucesso")

    conexao.commit()
    cursor.close()

    return redirect("/consultas_agendadas")

@app.route("/fila_pacientes")
def fila_pacientes():

    id_profissional = session.get("id_pessoa")

    cursor = conexao.cursor(dictionary=True, buffered=True)

    cursor.execute("""
        SELECT
            fila.numero_senha,
            pessoa.nome,
            consultas.data_consulta,
            consultas.horario
        FROM fila
        INNER JOIN consultas ON fila.id_consulta = consultas.id
        INNER JOIN paciente ON fila.id_paciente = paciente.id
        INNER JOIN pessoa ON paciente.id = pessoa.id
        WHERE fila.id_profissional = %s
        AND fila.atendido = 0
        ORDER BY consultas.data_consulta, consultas.horario
    """, (id_profissional,))

    fila = cursor.fetchall()
    cursor.close()

    return render_template("fila_pacientes.html", fila=fila)


@app.route("/quantidade_fila")
def quantidade_fila():

    id_profissional = session.get("id_pessoa")

    cursor = conexao.cursor(buffered=True)

    cursor.execute(
        "SELECT COUNT(*) FROM fila WHERE id_profissional = %s AND atendido = 0",
        (id_profissional,)
    )

    quantidade = cursor.fetchone()[0]
    cursor.close()

    return render_template("quantidade_fila.html", quantidade=quantidade)

if __name__=="__main__":
    app.run(debug=True)

