class Pessoa:
    def __init__(self, nome, idade, cpf, email, senha):
        self.nome = nome
        self.idade = idade
        self.cpf = cpf
        self.email = email
        self.senha = senha

    def salvar_pessoa(self, cursor, escolha):
        sql = """
        INSERT INTO pessoa (nome, idade, cpf, email, senha, escolha)
        VALUES (%s, %s, %s, %s, %s, %s)
        """
        valores = (self.nome, self.idade, self.cpf, self.email, self.senha, escolha)
        cursor.execute(sql, valores)
        return cursor.lastrowid


class Paciente(Pessoa):
    def __init__(self, nome, idade, cpf, email, senha, cartao_sus):
        super().__init__(nome, idade, cpf, email, senha)
        self.cartao_sus = cartao_sus

    def salvar(self, cursor):
        id_pessoa = self.salvar_pessoa(cursor, "Paciente")

        sql_paciente = """
        INSERT INTO paciente (id, cartao_sus)
        VALUES (%s, %s)
        """
        cursor.execute(sql_paciente, (id_pessoa, self.cartao_sus))

        return id_pessoa




class Profissional(Pessoa):
    def __init__(self, nome, idade, cpf, email, senha, crm, especialidade, id_posto):
        super().__init__(nome, idade, cpf, email, senha)
        self.crm = crm
        self.especialidade = especialidade
        self.id_posto = id_posto

    def salvar(self, cursor):
        id_pessoa = self.salvar_pessoa(cursor, "Profissional")

        sql_profissional = """
        INSERT INTO profissional (id, crm, especialidade, id_posto)
        VALUES (%s, %s, %s, %s)
        """
        cursor.execute(
            sql_profissional,
            (id_pessoa, self.crm, self.especialidade, self.id_posto)
        )

        return id_pessoa

    def descricao(self):
        return f"Dr(a). {self.nome} — {self.especialidade} (CRM: {self.crm})"
   