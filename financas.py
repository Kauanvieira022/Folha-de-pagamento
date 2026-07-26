class Financas:

    ANO_TABELAS = 2026

    VALOR_BENEFICIOS = {
        "Vale Transporte": 200,
        "Vale Refeição": 400,
        "Plano de Saúde": 600
    }

    def __init__(self, colaborador):
        self.colaborador = colaborador

    # -------------------------
    # INSS (PROGRESSIVO)
    # -------------------------

    def calcular_inss(self) -> float:

        salario = self.colaborador.salario

        faixas = [
            (1621.00, 0.075),
            (2902.84, 0.09),
            (4354.27, 0.12),
            (8475.55, 0.14)
        ]

        total_inss = 0
        limite_anterior = 0

        for limite, aliquota in faixas:

            if salario > limite:

                total_inss += (
                    (limite - limite_anterior)
                    * aliquota
                )

                limite_anterior = limite

            else:

                total_inss += (
                    (salario - limite_anterior)
                    * aliquota
                )

                return round(total_inss, 2)

        return round(total_inss, 2)

    # -------------------------
    # IRRF
    # -------------------------

    def calcular_irrf(self) -> float:

        salario = self.colaborador.salario
        inss = self.calcular_inss()
        dependentes = self.colaborador.dependentes

        deducoes_legais = (
            inss
            + (dependentes * 189.59)
        )

        desconto_simplificado = 607.20
        deducao = max(
            deducoes_legais,
            desconto_simplificado
        )
        base_calculo = max(0, salario - deducao)

        if base_calculo <= 2428.80:
            imposto = 0

        elif base_calculo <= 2826.65:
            imposto = (
                (base_calculo * 0.075)
                - 182.16
            )

        elif base_calculo <= 3751.05:
            imposto = (
                (base_calculo * 0.15)
                - 394.16
            )

        elif base_calculo <= 4664.68:
            imposto = (
                (base_calculo * 0.225)
                - 675.49
            )

        else:
            imposto = (
                (base_calculo * 0.275) - 908.73
            )

        imposto = max(0, imposto)

        if salario <= 5000:
            reducao = min(imposto, 312.89)
        elif salario <= 7350:
            reducao = max(
                0,
                978.62 - (0.133145 * salario)
            )
        else:
            reducao = 0

        return round(max(0, imposto - reducao), 2)

    # -------------------------
    # FGTS
    # -------------------------

    def calcular_fgts(self) -> float:

        return round(
            self.colaborador.salario * 0.08,
            2
        )

    # -------------------------
    # BENEFÍCIOS
    # -------------------------

    def calcular_total_beneficios(self) -> float:

        return round(sum(
            self.VALOR_BENEFICIOS.get(
                beneficio,
                0
            )
            for beneficio in self.colaborador.beneficios
        ), 2)

    # -------------------------
    # FÉRIAS
    # -------------------------

    def calcular_ferias(self):

        salario = self.colaborador.salario

        um_terco = round(salario / 3, 2)

        total_ferias = round(salario + um_terco, 2)

        return (
            salario,
            um_terco,
            total_ferias
        )

    # -------------------------
    # SALÁRIO LÍQUIDO
    # -------------------------

    def calcular_salario_liquido(self) -> float:

        salario = self.colaborador.salario

        inss = self.calcular_inss()

        irrf = self.calcular_irrf()

        beneficios = self.calcular_total_beneficios()

        return round(
            salario
            - inss
            - irrf
            + beneficios,
            2
        )

    # -------------------------
    # CUSTO EMPRESA
    # -------------------------

    def calcular_custo_empresa(self) -> float:

        salario = self.colaborador.salario

        fgts = self.calcular_fgts()

        beneficios = self.calcular_total_beneficios()

        return round(
            salario
            + fgts
            + beneficios,
            2
        )

    # -------------------------
    # HOLERITE
    # -------------------------

    def gerar_holerite(self) -> str:

        bruto = self.colaborador.salario

        inss = self.calcular_inss()

        irrf = self.calcular_irrf()

        fgts = self.calcular_fgts()

        beneficios_valor = (
            self.calcular_total_beneficios()
        )

        liquido = self.calcular_salario_liquido()

        custo_empresa = (
            self.calcular_custo_empresa()
        )

        (
            salario_ferias,
            um_terco,
            total_ferias
        ) = self.calcular_ferias()

        beneficios_lista = (
            ", ".join(self.colaborador.beneficios)
            if self.colaborador.beneficios
            else "Nenhum"
        )

        return f"""
================= HOLERITE =================

Matrícula: {self.colaborador.matricula}
Nome: {self.colaborador.nome}
Cargo: {self.colaborador.cargo}
Número de Dependentes: {self.colaborador.dependentes}

----------- SALÁRIO -----------
Salário Bruto: R$ {bruto:.2f}

----------- ENCARGOS ----------
INSS: R$ {inss:.2f}
IRRF: R$ {irrf:.2f}
FGTS (8%): R$ {fgts:.2f}

----------- BENEFÍCIOS --------
Benefícios:
{beneficios_lista}

Total Benefícios: R$ {beneficios_valor:.2f}

----------- FÉRIAS ------------
Salário Férias: R$ {salario_ferias:.2f}
1/3 Constitucional: R$ {um_terco:.2f}
Total Férias: R$ {total_ferias:.2f}

--- CUSTO PARCIAL DA EMPRESA ---
Custo Mensal Parcial: R$ {custo_empresa:.2f}

===================================
Salário Líquido: R$ {liquido:.2f}
===================================
"""
