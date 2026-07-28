from flask import Flask, render_template, request, redirect, session
import mysql.connector
from models import Pessoa, Paciente, Profissional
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

@app.route("/")
def inicio():
    return render_template("index.html")

@app.route("/escolha")
def escolha():
    return render_template("escolha.html")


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

        valores = (email, senha)

        cursor.execute(sql, valores)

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
            return "E-mail ou senha inválidos."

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
        cpf = request.form["cpf"]
        email = request.form["email"]
        sus = request.form["sus"]
        senha = request.form["senha"]
        confirmar_senha = request.form["confirmar_senha"]
        if senha != confirmar_senha:
            return "As senhas não são iguais"

        cursor = conexao.cursor(buffered=True)

        paciente = Paciente(nome, idade, cpf, email, senha, sus)
        paciente.salvar(cursor)

        conexao.commit()
        cursor.close()

        return redirect("/login")

    return render_template("cadastro_paciente.html")
      

@app.route("/painel_paciente")
def painel_paciente():
    return render_template("painel_paciente.html")


@app.route("/agendar", methods=["GET", "POST"])
def agendar():

    if request.method == "POST":

        id_paciente = session.get("id_pessoa")
        id_profissional = request.form["id_profissional"]
        id_posto = request.form["id_posto"]
        data_consulta = request.form["data_consulta"]
        horario = request.form["horario"]

        status = "Agendada"

        cursor = conexao.cursor(buffered=True)

        sql = """
        INSERT INTO consultas 
        (id_paciente, id_profissional, id_posto, data_consulta, horario, status)
        VALUES (%s, %s, %s, %s, %s, %s)
        """

        valores = (
            id_paciente,
            id_profissional,
            id_posto,
            data_consulta,
            horario,
            status
        )

        cursor.execute(sql, valores)

        conexao.commit()

        cursor.close()

        return redirect("/painel_paciente")

    cursor = conexao.cursor(dictionary=True, buffered=True)
    cursor.execute("""
        SELECT profissional.id, pessoa.nome, profissional.especialidade
        FROM pessoa
        INNER JOIN profissional ON pessoa.id = profissional.id
        WHERE profissional.disponivel = 1
    """)
    profissionais = cursor.fetchall()

    cursor.execute("SELECT id, nome FROM postos")
    postos = cursor.fetchall()

    cursor.close()

    return render_template(
        "agendar.html",
        profissionais=profissionais,
        postos=postos
    )

@app.route("/consultas")
def consultas():

    cursor = conexao.cursor(dictionary=True , buffered=True )

    cursor.execute("""
    SELECT id, data_consulta, horario, status
    FROM consultas
    WHERE id_paciente = %s
""", (session.get("id_pessoa"),))

    consultas = cursor.fetchall()

    cursor.close()

    return render_template(
        "consultas.html",
        consultas=consultas
    )

@app.route("/cancelar_consulta/<int:id_consulta>")
def cancelar_consulta(id_consulta):

    cursor = conexao.cursor(buffered=True)

    cursor.execute(
        "UPDATE consultas SET status = 'Cancelada' WHERE id = %s",
        (id_consulta,)
    )

    conexao.commit()

    cursor.close()

    return redirect("/consultas")
@app.route("/fila")
def fila():

    cursor = conexao.cursor(dictionary=True, buffered=True)

    cursor.execute("""
        SELECT numero_senha, horario_entrada
        FROM fila
    """)

    fila = cursor.fetchall()

    cursor.close()

    return render_template(
        "fila.html",
        fila=fila
    )

@app.route("/postos")
def postos():

    cursor = conexao.cursor(dictionary=True , buffered=True)

    cursor.execute("""
        SELECT nome, endereco
        FROM postos
    """)

    postos = cursor.fetchall()

    cursor.close()

    return render_template(
        "postos.html",
        postos=postos
    )

@app.route("/profissionais")
def profissionais_disponiveis():

    cursor = conexao.cursor(dictionary=True, buffered=True)

    cursor.execute("""
    SELECT nome, especialidade
    FROM pessoa
    INNER JOIN profissional
    ON pessoa.id = profissional.id
""")

    profissionais = cursor.fetchall()

    cursor.close()

    return render_template(
        "profissionais.html",
        profissionais=profissionais
    )

@app.route("/cadastro_profissional", methods=["GET", "POST"])
def cadastro_profissional():
    if request.method == "POST":

        nome = request.form["nome"]
        idade = int(request.form["idade"])
        cpf = request.form["cpf"]
        email = request.form["email"]
        senha = request.form["senha"]
        confirmar_senha = request.form["confirmar_senha"]
        if senha != confirmar_senha:
            return "As senhas não são iguais"
        if idade < 18:
            return "Cadastro não permitido. O profissional deve ter 18 anos ou mais."

        especialidade = request.form["especialidade"]
        registro = request.form["registro"]

        cursor = conexao.cursor(buffered=True)

        profissional = Profissional(nome, idade, cpf, email, senha, registro, especialidade)
        profissional.salvar(cursor)

        conexao.commit()
        cursor.close()

        return redirect("/login")

    return render_template("cadastro_profissional.html")

@app.route("/painel_profissional")
def painel_profissional():
    return render_template("painel_profissional.html")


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
    INNER JOIN paciente
        ON consultas.id_paciente = paciente.id
    INNER JOIN pessoa
        ON paciente.id = pessoa.id
    INNER JOIN profissional
        ON consultas.id_profissional = profissional.id
""")
    consultas = cursor.fetchall()

    cursor.close()

    return render_template(
        "consultas_agendadas.html",
        consultas=consultas
    )


@app.route("/finalizar_atendimento/<int:id_consulta>")
def finalizar_atendimento(id_consulta):

    cursor = conexao.cursor(buffered=True)

    cursor.execute(
        "UPDATE consultas SET status = 'Finalizada' WHERE id = %s",
        (id_consulta,)
    )

    conexao.commit()

    cursor.close()

    return redirect("/consultas_agendadas")


@app.route("/fila_pacientes")
def fila_pacientes():

    cursor = conexao.cursor(dictionary=True, buffered=True)

    cursor.execute("""
        SELECT
            fila.numero_senha,
            pessoa.nome,
            fila.horario_entrada,
            fila.atendido
        FROM fila
        INNER JOIN paciente ON fila.id_paciente = paciente.id
        INNER JOIN pessoa ON paciente.id = pessoa.id
        ORDER BY fila.numero_senha
    """)

    fila = cursor.fetchall()

    cursor.close()

    return render_template(
        "fila_pacientes.html",
        fila=fila
    )
@app.route("/quantidade_fila")
def quantidade_fila():

    cursor = conexao.cursor(buffered=True)

    cursor.execute("SELECT COUNT(*) FROM fila")

    quantidade = cursor.fetchone()[0]

    cursor.close()

    return render_template(
        "quantidade_fila.html",
        quantidade=quantidade
    )



if __name__=="__main__":
    app.run(debug=True)

