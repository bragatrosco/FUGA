exec("""
def auditar_saturacao_continua_v067():

    import bpy
    import numpy as np
    import math
    import time

    inicio = time.perf_counter()
    ns = bpy.app.driver_namespace

    assert ns[
        "FUGA_V067_CALIBRACAO_DEMANDA"
    ]["aprovado"]

    antiga = ns[
        "fuga_saturar_progressivamente_v067"
    ]

    lab = bpy.data.objects[
        "FUGA_Human_Laboratorio_V067"
    ]

    keys_antes = len(
        lab.data.shape_keys.key_blocks
    )

    def saturar(valor,limite):

        if isinstance(valor,(bool,np.bool_)):
            raise ValueError("Valor invalido")

        if isinstance(limite,(bool,np.bool_)):
            raise ValueError("Limite invalido")

        valor = float(valor)
        limite = float(limite)

        if (
            not math.isfinite(valor)
            or not math.isfinite(limite)
            or abs(valor)>1
            or not 0<=limite<=1
        ):
            raise ValueError("Entrada invalida")

        if limite==0:
            return 0.0

        if limite==1:
            return valor

        t = abs(valor)

        resultado = (
            limite*t
            /(limite+(1-limite)*t)
        )

        return math.copysign(
            min(resultado,limite),
            valor
        )

    print("="*60)
    print("FUGA V0.6.7 - AUDITORIA DA SATURACAO")
    print("="*60)

    limites = [
        0.0,0.01,0.05,0.1,
        0.35,0.4046875,
        0.503125,0.6234375,
        0.7734375,0.8515625,
        0.95,0.99,0.999,1.0
    ]

    testes = {}
    resultados = {}

    max_excesso = 0.0
    max_regressao = 0.0
    max_erro_extremo = 0.0
    max_erro_inversao = 0.0

    for limite in limites:

        valores = np.array([
            saturar(i/1000,limite)
            for i in range(1001)
        ])

        diferencas = np.diff(valores)

        excesso = max(
            0.0,
            float(valores.max()-limite)
        )

        regressao = max(
            0.0,
            float(-diferencas.min())
        )

        erro_extremo = abs(
            valores[-1]-limite
        )

        erro_inversao = max(
            abs(
                saturar(-i/100,limite)
                +saturar(i/100,limite)
            )
            for i in range(101)
        )

        monotona = regressao<=1e-12

        estrita = (
            limite==0
            or bool(np.all(diferencas>0))
        )

        ok = (
            valores[0]==0
            and excesso<=1e-12
            and monotona
            and estrita
            and erro_extremo<=1e-12
            and erro_inversao<=1e-12
        )

        resultados[limite] = {
            "aprovado":ok,
            "monotona":monotona,
            "estrita":estrita,
            "erro_extremo":erro_extremo
        }

        max_excesso = max(
            max_excesso,excesso
        )

        max_regressao = max(
            max_regressao,regressao
        )

        max_erro_extremo = max(
            max_erro_extremo,erro_extremo
        )

        max_erro_inversao = max(
            max_erro_inversao,erro_inversao
        )

        print(
            "Limite:",limite,
            "| Monotona:",monotona,
            "| Extremo:",valores[-1],
            "| OK:",ok
        )

    testes["LIMITES"] = all(
        r["aprovado"]
        for r in resultados.values()
    )

    print("="*60)
    print("CONTINUIDADE PROXIMA DE L=1")
    print("="*60)

    saltos = []

    for epsilon in (
        0.01,0.001,0.0001,0.000001
    ):

        limite = 1.0-epsilon

        salto_antigo = abs(
            antiga(1.0,1.0)
            -antiga(1.0,limite)
        )

        salto_novo = abs(
            saturar(1.0,1.0)
            -saturar(1.0,limite)
        )

        saltos.append({
            "epsilon":epsilon,
            "antigo":salto_antigo,
            "novo":salto_novo
        })

        print(
            "Epsilon:",epsilon,
            "| Atual:",round(salto_antigo,9),
            "| Experimental:",round(salto_novo,9)
        )

    testes["CONTINUIDADE_L1"] = all(
        abs(r["novo"]-r["epsilon"])<=1e-12
        for r in saltos
    )

    print("="*60)
    print("CONTINUIDADE EM RELACAO AO LIMITE")
    print("="*60)

    max_passo_limite = 0.0
    regressoes_limite = 0

    for t in np.linspace(0,1,101):

        valores = np.array([
            saturar(t,i/1000)
            for i in range(1001)
        ])

        dif = np.diff(valores)

        max_passo_limite = max(
            max_passo_limite,
            float(np.abs(dif).max())
        )

        regressoes_limite += int(
            np.count_nonzero(dif < -1e-12)
        )

    testes["CONTINUIDADE_L"] = (
        max_passo_limite<=0.001000000001
        and regressoes_limite==0
    )

    print("Passo maximo:",max_passo_limite)
    print("Regressoes:",regressoes_limite)

    print("="*60)
    print("IDENTIDADE E RESPOSTA INICIAL")
    print("="*60)

    identidade = all(
        saturar(i/1000,1.0)==i/1000
        for i in range(1001)
    )

    h = 0.00000001

    erro_derivada = max(
        abs(saturar(h,l)/h-1.0)
        for l in limites
        if l>0
    )

    testes["IDENTIDADE"] = identidade

    testes["RESPOSTA_INICIAL"] = (
        erro_derivada<=0.000001
    )

    print("Identidade em L=1:",identidade)
    print("Erro derivada inicial:",erro_derivada)

    print("="*60)
    print("ENTRADAS INVALIDAS")
    print("="*60)

    invalidos = [
        (1.1,0.5),
        (-1.1,0.5),
        (0.5,-0.1),
        (0.5,1.1),
        (float("nan"),0.5),
        (0.5,float("inf")),
        (True,0.5),
        (0.5,False)
    ]

    rejeitados = 0

    for valor,limite in invalidos:

        try:
            saturar(valor,limite)

        except ValueError:
            rejeitados += 1

    testes["INVALIDOS"] = (
        rejeitados==len(invalidos)
    )

    assert len(
        lab.data.shape_keys.key_blocks
    )==keys_antes

    aprovado = all(testes.values())

    ns["FUGA_V067_SATURACAO_CONTINUA"] = {
        "concluido":True,
        "aprovado":aprovado,
        "testes":testes,
        "resultados":resultados,
        "saltos":saltos,
        "max_excesso":max_excesso,
        "max_regressao":max_regressao,
        "max_erro_extremo":max_erro_extremo,
        "max_erro_inversao":max_erro_inversao,
        "max_passo_limite":max_passo_limite,
        "erro_derivada":erro_derivada,
        "validacao_geometrica":False,
        "integrado":False
    }

    if aprovado:

        ns[
            "fuga_saturar_continuamente_v067"
        ] = saturar

    print("="*60)
    print("RESULTADO GLOBAL")
    print("="*60)

    print("Criterios aprovados:",
        sum(testes.values()),"/",len(testes))

    print("Limites aprovados:",
        sum(
            r["aprovado"]
            for r in resultados.values()
        ),"/",len(limites))

    print("Amostras principais:",len(limites)*1001)
    print("Amostras entre limites:",101*1001)

    print("Excesso maximo:",max_excesso)
    print("Regressao maxima:",max_regressao)
    print("Erro extremo:",max_erro_extremo)
    print("Erro inversao:",max_erro_inversao)
    print("Invalidos rejeitados:",rejeitados,"/ 8")

    print("Motor anterior: PRESERVADO")
    print("Cache operacional: PRESERVADO")
    print("Shape keys preservadas:",keys_antes)
    print("Calibracoes executadas: 0")
    print("Avaliacoes geometricas: 0")
    print("Geometria modificada: NAO")
    print("Arquivos modificados: NAO")

    print("Tempo total (s):",round(
        time.perf_counter()-inicio,3
    ))

    print("AUDITORIA DA SATURACAO:",
        "OK" if aprovado else "REVISAR")

    print("="*60)

auditar_saturacao_continua_v067()
""")
