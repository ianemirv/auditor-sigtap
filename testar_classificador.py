# Testa o classificador no terminal, sem servidor.
# Rodar na raiz do projeto: python testar_classificador.py

import json

from app.models.repositorio import RepositorioProcedimentos
from app.models.classificador import ClassificadorPalavrasChave


repositorio = RepositorioProcedimentos()
classificador = ClassificadorPalavrasChave(repositorio.listar())

with open('app/controllers/db/textos_teste.json', 'r', encoding='utf-8') as arquivo:
    textos = json.load(arquivo)

textos_certos = 0   # textos em que a lista sugerida é igual ao gabarito
acertos = 0         # procedimento sugerido e que está no gabarito
sobras = 0          # procedimento sugerido, mas que NÃO está no gabarito (alarme falso)
faltas = 0          # procedimento do gabarito que o classificador NÃO sugeriu

for numero, caso in enumerate(textos, start=1):
    sugestoes = classificador.sugerir(caso['texto'])

    sugeridos = []
    for sugestao in sugestoes:
        sugeridos.append(sugestao.procedimento.codigo)

    gabarito = caso['gabarito']
    certo = sorted(sugeridos) == sorted(gabarito)
    if certo:
        textos_certos += 1

    print('Texto', numero, '-', 'OK' if certo else 'DIFERENTE')
    print('  ', caso['texto'])
    for sugestao in sugestoes:
        print('   sugerido:', sugestao.procedimento.nome, '| pontuação', round(sugestao.pontuacao, 2))

    for codigo in sugeridos:
        if codigo in gabarito:
            acertos += 1
        else:
            sobras += 1
            print('   sobrou:', codigo)

    for codigo in gabarito:
        if codigo not in sugeridos:
            faltas += 1
            print('   faltou:', codigo)
    print()


def porcentagem(parte, total):
    if total == 0:
        return 0.0
    return 100 * parte / total


# Precisão: das sugestões feitas, quantas estavam certas?
precisao = porcentagem(acertos, acertos + sobras)
# Recall (revocação): dos procedimentos do gabarito, quantos foram encontrados?
recall = porcentagem(acertos, acertos + faltas)

print('=== Resultado ===')
print('Textos com resultado igual ao gabarito:', textos_certos, 'de', len(textos))
print('Procedimentos no gabarito:', acertos + faltas)
print('Acertos:', acertos, '| Sobras (alarmes falsos):', sobras, '| Faltas:', faltas)
print('Precisão: %.1f%%' % precisao)
print('Recall:   %.1f%%' % recall)
