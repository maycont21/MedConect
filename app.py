from flask import Flask, render_template, request, redirect
import mysql.connector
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

@app.route("/")
def inicio():
    return render_template("index.html")

@app.route("/escolha")
def escolha():
    return render_template("escolha.html")


@app.route("/Login", methods= ["GET","POST"])
def login():
    if request.method=="POST":
        email = request.form["email"]
        senha = request.form["senha"]

        return f"Você digitou: {email} - {senha}"
    return render_template("login.html")




@app.route("/cadastro_Paciente", methods=["GET", "POST"])
def cadastro_paciente():
    if request.method == "POST":
        nome = request.form["nome"]
        idade = request.form["idade"]
        cpf = request.form["cpf"]
        email = request.form["email"]
        senha = request.form["senha"]
        sus = request.form["sus"]

        cursor = conexao.cursor()

        sql = """
        INSERT INTO pessoa (nome, idade, cpf, email, senha)
        VALUES (%s, %s, %s, %s, %s)
        """

        valores = (nome, idade, cpf, email, senha)

        cursor.execute(sql, valores)

        id_pessoa = cursor.lastrowid

        sql_paciente = """
        INSERT INTO paciente (sus, id_pessoa)
        VALUES (%s, %s)
        """

        valores_paciente = (sus, id_pessoa)

        cursor.execute(sql_paciente, valores_paciente)

        conexao.commit()

        cursor.close()

        return "Paciente cadastrado com sucesso!"

    return render_template("cadastro_paciente.html")

      

  
    

@app.route("/painel_paciente")
def painel_paciente():
    return render_template("painel_paciente.html")



@app.route("/agendar", methods=["GET", "POST"])
def agendar_consulta():
    if request.method == "POST":

        data = request.form["data"]
        horario = request.form["horario"]

       

        return "Consulta solicitada!"

    return render_template("agendar.html")


@app.route("/fila", methods=["GET", "POST"])
def fila():
    if request.method == "POST":

        
        return "Paciente entrou na fila!"

    return render_template("fila.html")

@app.route("/postos")
def postos():
    return render_template("postos.html")

@app.route("/profissionais")
def profissionais():
    return render_template("profissionais.html")

@app.route("/Cadastro_Profissional", methods=["GET", "POST"])
def cadastro_profissional():
    if request.method == "POST":

        nome = request.form["nome"]
        idade = request.form["idade"]
        cpf = request.form["cpf"]
        email = request.form["email"]
        senha = request.form["senha"]

        especialidade = request.form["especialidade"]
        registro = request.form["registro_profissional"]

        cursor = conexao.cursor()

        sql = """
        INSERT INTO pessoa (nome, idade, cpf, email, senha)
        VALUES (%s, %s, %s, %s, %s)
        """

        valores = (nome, idade, cpf, email, senha)

        cursor.execute(sql, valores)

        id_pessoa = cursor.lastrowid

        sql_profissional = """
        INSERT INTO profissional (especialidade, registro_profissional, id_pessoa)
        VALUES (%s, %s, %s)
        """

        valores_profissional = (especialidade, registro, id_pessoa)

        cursor.execute(sql_profissional, valores_profissional)

        conexao.commit()

        cursor.close()

        return "Profissional cadastrado com sucesso!"

    return render_template("cadastro_profissional.html")

@app.route("/painel_profissional")
def painel_profissional():
    return render_template("painel_profissional.html")

@app.route("/consultas_agendadas")
def consultas_agendadas():
    return render_template("consultas_agendadas.html")

@app.route("/fila_pacientes")
def fila_pacientes():
    return render_template("fila_pacientes.html")

@app.route("/quantidade_fila")
def quantidade_fila():
    return render_template("quantidade_fila.html")



if __name__=="__main__":
    app.run(debug=True)

