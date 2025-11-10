import textwrap
from datetime import datetime, date
from functools import wraps

# ==============================================================================
# 1. DECORADOR DE LOG
# ==============================================================================

def log_transacao(funcao):
    """Decorador que registra a data, hora e tipo de transação."""
    @wraps(funcao)
    def wrapper(*args, **kwargs):
        resultado = funcao(*args, **kwargs)
        nome_transacao = funcao.__name__.replace('_', ' ').title()
        
        print(f"[{datetime.now().strftime('%d-%m-%Y %H:%M:%S')}] - LOG: {nome_transacao} concluída.")
        
        return resultado
    return wrapper

# ==============================================================================
# 2. CLASSES DE MODELO (Cliente, Conta, Transacao)
# ==============================================================================

class Transacao:
    # Interface base
    @property
    def valor(self): pass
    def registrar(self, conta): pass

class Deposito(Transacao):
    def __init__(self, valor):
        self._valor = valor

    @property
    def valor(self):
        return self._valor

    def registrar(self, conta):
        sucesso = conta.depositar(self.valor)
        if sucesso:
            conta.historico.adicionar_transacao({
                "tipo": "Depósito",
                "valor": self.valor,
                "data": datetime.now().strftime('%d-%m-%Y %H:%M:%S')
            })
            return True
        return False

class Saque(Transacao):
    def __init__(self, valor):
        self._valor = valor

    @property
    def valor(self):
        return self._valor

    def registrar(self, conta):
        sucesso = conta.sacar(self.valor)
        if sucesso:
            conta.historico.adicionar_transacao({
                "tipo": "Saque",
                "valor": self.valor,
                "data": datetime.now().strftime('%d-%m-%Y %H:%M:%S')
            })
            return True
        return False

class Historico:
    """Gerencia o histórico de transações e implementa o Gerador de Relatórios."""
    def __init__(self):
        self._transacoes = []

    @property
    def transacoes(self):
        return self._transacoes

    def adicionar_transacao(self, transacao):
        self._transacoes.append(transacao)

    # Função Geradora para relatórios
    def transacoes_por_tipo(self, tipo=None):
        """Gera transações da conta, opcionalmente filtradas por tipo."""
        for transacao in self._transacoes:
            if tipo is None or transacao['tipo'].lower() == tipo.lower():
                yield transacao

class Conta:
    def __init__(self, numero, cliente):
        self._saldo = 0
        self._numero = numero
        self._agencia = "0001"
        self._cliente = cliente
        self._historico = Historico()
        cliente.adicionar_conta(self)

    @classmethod
    def nova_conta(cls, cliente, numero):
        return cls(numero, cliente)

    @property
    def saldo(self): return self._saldo
    @property
    def numero(self): return self._numero
    @property
    def agencia(self): return self._agencia
    @property
    def cliente(self): return self._cliente
    @property
    def historico(self): return self._historico

    # Regra: Positional Only (uso de /)
    def depositar(self, valor, /):
        if valor > 0:
            self._saldo += valor
            return True
        print("\n@@@ Operação falhou! O valor informado é inválido. @@@")
        return False

    def sacar(self, valor, /):
        pass # Implementado em ContaCorrente

class ContaCorrente(Conta):
    # Novo limite de 10 transações no total (Saque + Depósito)
    def __init__(self, numero, cliente, limite=2500, limite_saques=3, limite_transacoes=10):
        super().__init__(numero, cliente)
        self._limite = limite
        self._limite_saques = limite_saques
        self._limite_transacoes = limite_transacoes # NOVO LIMITE

    # Regra: Positional Only (uso de /)
    def depositar(self, valor, /):
        numero_transacoes = len(self.historico.transacoes)
        if numero_transacoes >= self._limite_transacoes:
            print("\n@@@ Operação falhou! Limite de 10 transações diárias excedido. @@@")
            return False
            
        return super().depositar(valor)

    # Regra: Positional Only (uso de /)
    def sacar(self, valor, /):
        numero_transacoes = len(self.historico.transacoes)
        if numero_transacoes >= self._limite_transacoes:
            print("\n@@@ Operação falhou! Limite de 10 transações diárias excedido. @@@")
            return False

        numero_saques = len([t for t in self.historico.transacoes if t['tipo'] == 'Saque'])
        
        excedeu_saldo = valor > self.saldo
        excedeu_limite = valor > self._limite
        excedeu_saques = numero_saques >= self._limite_saques

        if excedeu_saldo:
            print("\n@@@ Operação falhou! Você não tem saldo suficiente. @@@")
            return False
        elif excedeu_limite:
            print("\n@@@ Operação falhou! O valor do saque excede o limite (R$ 2500.00). @@@")
            return False
        elif excedeu_saques:
            print(f"\n@@@ Operação falhou! Número máximo de saques diários ({self._limite_saques}) excedido. @@@")
            return False
        elif valor > 0:
            self._saldo -= valor
            print("\n=== Saque realizado com sucesso! ===")
            return True

        print("\n@@@ Operação falhou! O valor informado é inválido. @@@")
        return False

    # Regra: Positional Only (saldo) e Keyword Only (extrato/historico)
    def exibir_extrato(self):
        print("\n================ EXTRATO ================")
        
        transacoes_geradas = list(self.historico.transacoes_por_tipo())

        if not transacoes_geradas:
            print("Não foram realizadas movimentações.")
        else:
            for transacao in transacoes_geradas:
                print(f"{transacao['tipo']}:\tR$ {transacao['valor']:.2f} ({transacao['data']})")

        print(f"\nSaldo:\t\tR$ {self.saldo:.2f}")
        print("==========================================")


class Cliente:
    """Classe base para Pessoa Física e Jurídica."""
    def __init__(self, endereco):
        self._endereco = endereco
        self._contas = []

    @property
    def contas(self): return self._contas

    def adicionar_conta(self, conta):
        self._contas.append(conta)

    def realizar_transacao(self, conta, transacao):
        # Transação (objeto) sabe como se registrar na conta
        return transacao.registrar(conta)


class PessoaFisica(Cliente):
    """Cliente Pessoa Física. Requer validação de idade (18+)."""
    def __init__(self, nome, data_nascimento, cpf, endereco):
        super().__init__(endereco)
        self._cpf = cpf
        self._nome = nome
        self._data_nascimento = data_nascimento

    @property
    def cpf(self): return self._cpf
    @property
    def nome(self): return self._nome


class PessoaJuridica(Cliente):
    """Cliente Pessoa Jurídica. Sem validação de idade, usa CNPJ."""
    def __init__(self, nome_fantasia, cnpj, endereco):
        super().__init__(endereco)
        self._cnpj = cnpj
        self._nome_fantasia = nome_fantasia

    @property
    def cnpj(self): return self._cnpj
    @property
    def nome(self): return self._nome_fantasia # Usa nome fantasia como nome


# 3. ITERADOR PERSONALIZADO
class ContasIterador:
    """Permite iterar sobre a lista de Contas do banco."""
    def __init__(self, contas):
        self._contas = contas
        self._index = 0

    def __iter__(self):
        return self

    def __next__(self):
        if self._index >= len(self._contas):
            raise StopIteration
        
        conta = self._contas[self._index]
        self._index += 1
        
        return {
            "Agência": conta.agencia,
            "Conta": conta.numero,
            "Saldo": f"R$ {conta.saldo:.2f}",
            "Titular": conta.cliente.nome,
            "Documento": conta.cliente.cpf if hasattr(conta.cliente, 'cpf') else conta.cliente.cnpj,
            "Tipo": "PF" if hasattr(conta.cliente, 'cpf') else "PJ"
        }

# ==============================================================================
# 4. FUNÇÕES DE UTILIDADE E MAIN
# ==============================================================================

def menu():
    """Exibe o menu de opções e retorna a escolha do usuário."""
    menu_text = """\n
    =============== MENU ===============
    [d]\tDepositar
    [s]\tSacar
    [e]\tExtrato
    [nu]\tNovo Usuário (PF/PJ)
    [nc]\tNova Conta
    [lc]\tListar Contas
    [lr]\tGerar Relatório (Tipo)
    [q]\tSair
    => """
    return input(textwrap.dedent(menu_text))


def filtrar_cliente(documento, clientes):
    """Busca um cliente na lista pelo CPF ou CNPJ."""
    documento_limpo = ''.join(filter(str.isdigit, documento)) 
    
    # Filtra por CPF (PessoaFisica) ou CNPJ (PessoaJuridica)
    clientes_filtrados = [
        cliente for cliente in clientes 
        if (hasattr(cliente, 'cpf') and cliente.cpf == documento_limpo) or
           (hasattr(cliente, 'cnpj') and cliente.cnpj == documento_limpo)
    ]
    return clientes_filtrados[0] if clientes_filtrados else None


@log_transacao
def criar_cliente(clientes):
    """Cria um novo cliente, tratando PF (com validação de idade) ou PJ."""
    
    while True:
        tipo = input("Informe o tipo de cliente (PF/PJ): ").upper()
        if tipo in ("PF", "PJ"):
            break
        print("@@@ Tipo de cliente inválido. Digite PF ou PJ. @@@")

    endereco = input("Informe o endereço (logradouro, nro - bairro - cidade/sigla estado): ")

    if tipo == "PF":
        cpf_input = input("Informe o CPF (somente números): ")
        cpf_limpo = ''.join(filter(str.isdigit, cpf_input)) 

        if len(cpf_limpo) != 11:
            print("\n@@@ CPF inválido. Certifique-se de digitar 11 dígitos. @@@")
            return

        cliente = filtrar_cliente(cpf_limpo, clientes)
        if cliente:
            print("\n@@@ Operação falhou! Já existe cliente com esse CPF! @@@")
            return

        nome = input("Informe o nome completo: ")
        data_nascimento = input("Informe a data de nascimento (dd-mm-aaaa): ")

        # VALIDAÇÃO DE IDADE (18+)
        try:
            nascimento = datetime.strptime(data_nascimento, '%d-%m-%Y').date()
            hoje = date.today()
            idade = hoje.year - nascimento.year - ((hoje.month, hoje.day) < (nascimento.month, nascimento.day))

            if idade < 18:
                print("@@@ Cliente PF deve ser maior de 18 anos para abrir conta. @@@")
                return
        except ValueError:
            print("@@@ Formato de data inválido. Use dd-mm-aaaa. @@@")
            return

        novo_cliente = PessoaFisica(nome=nome, data_nascimento=data_nascimento, cpf=cpf_limpo, endereco=endereco)
    
    elif tipo == "PJ":
        cnpj_input = input("Informe o CNPJ (somente números): ")
        cnpj_limpo = ''.join(filter(str.isdigit, cnpj_input)) 
        
        if len(cnpj_limpo) != 14:
            print("\n@@@ CNPJ inválido. Certifique-se de digitar 14 dígitos. @@@")
            return

        cliente = filtrar_cliente(cnpj_limpo, clientes)
        if cliente:
            print("\n@@@ Operação falhou! Já existe cliente com esse CNPJ! @@@")
            return

        nome_fantasia = input("Informe o Nome Fantasia: ")
        
        novo_cliente = PessoaJuridica(nome_fantasia=nome_fantasia, cnpj=cnpj_limpo, endereco=endereco)

    clientes.append(novo_cliente)
    print("=== Cliente criado com sucesso! ===")


@log_transacao
def criar_conta(numero_conta, clientes, contas):
    """Cria uma ContaCorrente e a vincula a um cliente existente pelo CPF ou CNPJ."""
    documento = input("Informe o CPF/CNPJ do cliente para vincular a conta (somente números): ")
    cliente = filtrar_cliente(documento, clientes) 

    if cliente:
        # Usa a classe ContaCorrente para aplicar limites e o histórico
        conta = ContaCorrente.nova_conta(cliente=cliente, numero=numero_conta)
        contas.append(conta)
        print("=== Conta criada com sucesso! ===")
        return numero_conta + 1
    
    print("\n@@@ Cliente não encontrado, fluxo de criação de conta encerrado! @@@")
    return numero_conta


def main():
    clientes = []
    contas = []
    numero_conta = 1

    while True:
        opcao = menu()
        
        # Lógica de busca e seleção de Cliente/Conta
        if opcao in ("d", "s", "e", "lr"):
            if not clientes:
                print("\n@@@ É necessário cadastrar um cliente (opção 'nu') antes de transacionar. @@@")
                continue

            documento = input("Informe o CPF/CNPJ do cliente: ")
            cliente = filtrar_cliente(documento, clientes)

            if not cliente:
                print("\n@@@ Cliente não encontrado. @@@")
                continue
            
            if not cliente.contas:
                print("\n@@@ Cliente não possui contas. Crie uma (opção 'nc'). @@@")
                continue
            
            # Assume a primeira conta para simplificação (poderia usar buscar_conta_cliente se houvesse muitas contas)
            conta_selecionada = cliente.contas[0]


        if opcao == "d":
            try:
                valor = float(input("Informe o valor do depósito: "))
                transacao = Deposito(valor)
                cliente.realizar_transacao(conta_selecionada, transacao)
            except ValueError:
                print("\n@@@ Entrada inválida. Por favor, digite um valor numérico. @@@")

        elif opcao == "s":
            try:
                valor = float(input("Informe o valor do saque: "))
                transacao = Saque(valor)
                cliente.realizar_transacao(conta_selecionada, transacao)
            except ValueError:
                print("\n@@@ Entrada inválida. Por favor, digite um valor numérico. @@@")

        elif opcao == "e":
            conta_selecionada.exibir_extrato()

        elif opcao == "nu":
            criar_cliente(clientes) 

        elif opcao == "nc":
            numero_conta = criar_conta(numero_conta, clientes, contas)
            
        elif opcao == "lc":
            print("\n================ LISTA DE CONTAS ================")
            
            # Itera usando o ITERADOR PERSONALIZADO (ContasIterador)
            for info_conta in ContasIterador(contas):
                print(f"Tipo: {info_conta['Tipo']} | Agência: {info_conta['Agência']} | Conta: {info_conta['Conta']} | Titular: {info_conta['Titular']} | Saldo: {info_conta['Saldo']}")
            
            print("=================================================\n")

        elif opcao == "lr": # Gerador de Relatórios
            tipo = input("Filtrar por tipo (Depósito/Saque) ou deixe em branco para todos: ")
            
            print("\n======== RELATÓRIO DE TRANSAÇÕES (GERADOR) ========")
            
            # Itera sobre o Gerador de Relatórios (transacoes_por_tipo)
            relatorio = conta_selecionada.historico.transacoes_por_tipo(tipo=tipo)
            
            transacoes_encontradas = False
            for t in relatorio:
                print(f"Data: {t['data']} | Tipo: {t['tipo']:<10} | Valor: R$ {t['valor']:.2f}")
                transacoes_encontradas = True
                
            if not transacoes_encontradas:
                print(f"Nenhuma transação do tipo '{tipo if tipo else 'Todos'}' encontrada.")

            print("=================================================\n")

        elif opcao == "q":
            print("\nObrigado por usar nosso sistema bancário. Até logo! 👋")
            break

        else:
            print("\n@@@ Operação inválida, por favor selecione novamente a operação desejada. @@@")

if __name__ == "__main__":
    main()