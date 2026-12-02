# Auditor SIGTAP

Detecção de **subfaturamento** em atendimentos do SUS a partir do texto clínico.

O sistema lê o texto escrito pelo profissional de saúde, identifica os procedimentos da
tabela SIGTAP citados nele e compara com o que foi de fato faturado. Quando um procedimento
aparece no texto mas não foi cobrado, o sistema gera um alerta para o auditor.

> Todos os textos clínicos do projeto são **fictícios**. Nenhum dado de paciente real é usado.

## O problema

Na auditoria de contas hospitalares, conferir se tudo o que foi feito no paciente foi cobrado
exige ler o registro clínico e cruzar com a lista de procedimentos faturados. Feito à mão,
isso é lento e fácil de deixar passar. Procedimento realizado e não faturado é receita que
o hospital deixa de receber.

## Como funciona

```mermaid
flowchart LR
    A[Texto clínico] --> B[Normalização<br>minúsculas, sem acentos]
    B --> C[Classificador<br>sugere procedimentos SIGTAP]
    C --> D[Analisador de faturamento]
    E[Procedimentos faturados] --> D
    D --> F[Alerta: citado e não faturado]
    D --> G[Aviso: faturado sem evidência no texto]
```

1. **Normalização:** o texto vira minúsculo e perde acentos e pontuação.
2. **Classificação:** cada procedimento do catálogo tem palavras-chave e sinônimos
   (ex.: "ECG", "eletrocardiograma"). A pontuação é a fração das palavras-chave encontradas
   no texto; a partir de 0,3 o procedimento é sugerido.
3. **Análise:** as sugestões são comparadas com os códigos faturados, gerando dois tipos de aviso:
   - **citado e não faturado** → possível subfaturamento;
   - **faturado sem evidência no texto** → cobrança a conferir.
4. **Justificativa:** na tela do atendimento, as palavras que geraram cada sugestão ficam
   destacadas no texto, para o auditor ver o motivo do alerta.

O catálogo atual tem 16 procedimentos SIGTAP de laboratório, imagem e eletrocardiograma.

## Resultados

Avaliação em 16 textos clínicos fictícios com gabarito anotado à mão
(`app/controllers/db/textos_teste.json`). Para reproduzir: `python testar_classificador.py`.

| Medida | Valor |
|---|---|
| Procedimentos no gabarito | 30 |
| Acertos / alarmes falsos / faltas | 29 / 2 / 1 |
| **Precisão** (das sugestões, quantas estavam certas) | **93,5%** |
| **Recall** (dos procedimentos do gabarito, quantos foram achados) | **96,7%** |
| Textos com resultado idêntico ao gabarito | 13 de 16 |

Os três erros foram colocados de propósito no conjunto de teste, para mostrar os limites
da busca por palavras-chave:

| Texto (trecho) | O que aconteceu | Por quê |
|---|---|---|
| "Solicitada tomografia de crânio, mas o paciente **recusou** o exame." | Sugeriu a tomografia | Não entende **negação** |
| "Paciente evoluiu com **PCR**, revertida após dois ciclos de RCP." | Sugeriu proteína C reativa | **Sigla ambígua**: aqui PCR é parada cardiorrespiratória |
| "Realizada **ultrasonografia** abdominal" | Não sugeriu a ultrassonografia | **Grafia diferente** da palavra-chave |

## Limitações e próximos passos

- **Poucos dados:** são 16 textos fictícios, escritos pela mesma pessoa que escolheu as
  palavras-chave, então os números tendem a ser otimistas. O próximo passo é um conjunto maior,
  escrito por outras pessoas.
- **Negação e contexto:** tratar frases como "não realizado" e "recusou", e usar as palavras
  ao redor de uma sigla para decidir o seu sentido.
- **Variações de escrita:** busca aproximada para erros de digitação e abreviações.
- **Outro classificador:** `ClassificadorPalavrasChave` é filha da classe abstrata
  `Classificador`. Um método baseado em embeddings ou em um modelo de linguagem pode entrar
  no lugar sem mudar o resto do sistema, e ser comparado com o atual no mesmo conjunto de teste.
- **Catálogo maior:** ampliar além dos 16 procedimentos atuais.

## O sistema

Além da análise, o projeto é uma aplicação web completa em Python (Bottle):

- cadastro de atendimentos (texto + procedimentos faturados) e do catálogo SIGTAP;
- login com dois perfis: **codificador** (cadastra atendimentos) e **administrador** (tudo);
- senhas guardadas só como hash (PBKDF2 com SHA-256 e sal por usuário) e cookie de login assinado;
- **auditoria em tempo real:** com WebSocket, o painel do administrador recebe o alerta no momento
  em que alguém salva um atendimento com procedimento não faturado.

## Como rodar

1. Instalar as bibliotecas: `python -m pip install -r requirements.txt`
   (Bottle, gevent e gevent-websocket)
2. Na raiz do projeto: `python route.py`
3. Abrir http://localhost:8080 e clicar em "Entrar no sistema".

| Usuário de teste | Senha | Perfil |
|---|---|---|
| `admin` | `admin123` | Administrador |
| `marina` | `marina123` | Codificador |

Os usuários já vêm em `app/controllers/db/usuarios.json`; para recriá-los, use `python criar_usuarios.py`.

**Para ver a auditoria em tempo real:** entre como `admin` e abra **Auditoria ao vivo**. Numa janela
anônima, entre como `marina` e cadastre um atendimento sem marcar um procedimento citado no texto.
O alerta aparece na hora na janela do administrador.

Com Docker:

1. `docker build -t bmvci .`
2. `docker run -d -p 8080:8080 -v $(pwd):/bmeta bmvci`

## Estrutura do código

| Onde | O quê |
|---|---|
| `app/models/classificador.py` | `Classificador` (abstrata) e `ClassificadorPalavrasChave` |
| `app/models/analisador.py` | `AnalisadorFaturamento`: compara sugestões com o faturado |
| `app/models/` (demais) | `Procedimento`, `Atendimento`, `Sugestao`, `Usuario`, repositórios em JSON, `NotificadorAuditoria` |
| `app/controllers/` | Regras de cada página; os dados ficam em `app/controllers/db/` |
| `app/views/` e `app/static/` | Páginas, CSS e JavaScript |
| `testar_classificador.py` | Avaliação do classificador no conjunto de teste |

## Sobre

Desenvolvido por Ian Emir Viana Ferraz, estudante de Engenharia de Software na UnB.
O projeto começou como trabalho final da disciplina de Orientação a Objetos, a partir da
estrutura BMVC fornecida na disciplina.
