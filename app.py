from flask import Flask, render_template, request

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





@app.route("/Cadastro_Paciente" ,  methods=["GET", "POST"])
def cadastro_paciente():
    if request.method=="POST":
        nome=request.form["nome"]
        idade = request.form["idade"]
        cpf = request.form["cpf"]
        email = request.form["email"]
        senha = request.form["senha"]
        sus = request.form["sus"]

        return f"""
        Paciente cadastrado:<br>
        Nome: {nome}<br>
        Idade: {idade}<br>
        Email: {email}<br>
        SUS: {sus}
        """
    return render_template("cadastro_paciente.html")

@app.route("/painel_paciente")
def painel_paciente():
    return render_template("painel_paciente.html")



@app.route("/consultas")
def consultas():
    return render_template("consultas.html")



@app.route("/fila")
def fila():
    return render_template("fila.html")

@app.route("/postos")
def postos():
    return render_template("postos.html")

@app.route("/profissionais")
def profissionais():
    return render_template("profissionais.html")

@app.route("/Cadastro_Profissional" , methods=["GET" , "POST"])
def cadastro_profissional():
    if request.method=="POST":
        nome = request.form["nome"]
        idade = request.form["idade"]
        cpf = request.form["cpf"]
        email = request.form["email"]
        senha = request.form["senha"]
        registro = request.form["registro"]
        especialidade = request.form["especialidade"]
        return f"""
        Profissional cadastrado:<br>
        Nome: {nome}<br>
        Idade: {idade}<br>
        Email: {email}<br>
        Registro: {registro}<br>
        Especialidade: {especialidade}
        """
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

