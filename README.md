# CIVITAS

Inteligência Estatística para o Controle Externo. Consulta de indicadores de Roraima e de seus 15 municípios, em português brasileiro.

## Executar

Use Python 3.13, Node.js 22.13 ou superior, npm e o ZIP original na raiz. Node é necessário para compilar o frontend e executar os testes de interface.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m backend.importar
npm ci
npm run build
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Abra [CIVITAS](http://127.0.0.1:8000/) ou a [documentação interativa da API](http://127.0.0.1:8000/docs). Em uma instalação já importada basta ativar o ambiente e executar o último comando. Reimportar sem --online restaura o retrato original de dezembro de 2026.

## Arquitetura

- React e Vite em web/src. O componente Explorer mantém os filtros. Results consulta a API com paginação e Series carrega o histórico sob demanda. A interface usa Inter local e Lucide React. O FastAPI serve web/dist após npm run build. Para desenvolvimento, mantenha o FastAPI em 8000 e rode npm run dev em outro terminal. O Vite encaminha /api para o FastAPI.
- O backend em backend/main.py valida parâmetros com FastAPI. backend/queries.py executa filtros, pesquisa sem acentos, paginação e seleção temporal em SQL. backend/export.py produz CSV UTF-8 com separador ponto e vírgula e XLSX, com códigos como texto, números nativos, valores originais e proveniência.
- O importador backend/importar.py lê o ZIP ou consulta as APIs. backend/storage.py cria uma nova base SQLite com chaves estrangeiras, testa sua integridade e a publica por troca atômica no mesmo volume. As consultas abrem conexões somente de leitura. O processo de atualização é independente.
- SQLite atende à carga inicial de leitura em um host. Não compartilhe esse arquivo entre máquinas. Para escrita concorrente ou várias réplicas com armazenamento independente, migre a camada de persistência e as consultas específicas de SQLite para um serviço de banco como PostgreSQL. Não houve ensaio de carga.

## Dados e cobertura

O retrato original de 16/12/2026 no ZIP inclui 6.521 registros das pesquisas, dos quais 14 são marcadores de indisponibilidade, e 16 registros do PIB a preços correntes em mil reais, variável 37 da tabela SIDRA 5938; são 6.523 valores válidos em 148 indicadores. O ZIP permanece intacto. Para recuperar a Educação, que falhou por timeout na coleta inicial, o importador coleta as pesquisas 13 (Censo escolar, 118 indicadores com valor válido) e 40 (IDEB, 17 indicadores) por localidade: as respostas brutas são arquivadas em coletas e em um cache local ignorado pelo Git em backend/complemento, reutilizado nas importações offline. Com esse cache, a base publicada passa a ter 283 indicadores e 26.788 valores válidos (41.354 registros, incluindo marcadores preservados), com o PIB na chave local pib. Em um clone novo sem cache, execute uma vez `python -m backend.importar --online` para baixar o complemento; sem rede e sem cache, a importação offline reconstrói apenas os 148 indicadores do ZIP. Há dados textuais. Saneamento e habitação ficam fora desta carga por falta de resultados específicos confirmados. O importador usa apenas os códigos do [Geodata BR](https://github.com/tbrugz/geodata-br/blob/master/geojson/geojs-14-mun.json), CC0, para validar a cobertura territorial.

O modelo relaciona places, indicators, periods, sources e observations. Cada observação tem chave (id, year, code), valor original em texto, nota, disponibilidade e referência ao endpoint. O cadastro reconcilia códigos IBGE de seis e sete dígitos. O período pode ser ano, intervalo ou hífen quando ausente. Marcadores são preservados. Zero continua válido. A tabela collection registra a coleta. A data de publicação da pesquisa pode estar ausente.

## Consulta centralizada

Selecione o estado ou município, o período e um tema da grade inspirada em exemplo.png. Clique novamente para desfazer a seleção. Gestão pública reúne Administração e Finanças públicas. Limpar filtros preserva a localidade. Mais recente considera o último resultado de cada indicador, que pode variar entre linhas. A área de resultados é um painel horizontal de cartões agrupados por subárea, com valor, unidade, período, variação sobre o período anterior e minigráfico da série; a busca por palavra-chave permanece apenas na API.

Dentro de uma área temática, o painel oferece uma busca restrita àquela área, com sugestões do catálogo conforme o usuário digita (setas, Enter e Escape funcionam no campo); a consulta e a exportação seguem o termo escolhido. Cada subárea pode ser minimizada ou expandida individualmente, e o botão do cabeçalho minimiza ou mostra todas de uma vez.

Abra um cartão para ver a série inteira, com fontes e notas por período. A consulta de resultados enriquecida inclui `previous` (período anterior) e `history` (até 12 pontos recentes) quando o indicador é quantitativo. A exportação superior inclui os resultados filtrados de todas as páginas até o limite de 500, suficiente para os 149 indicadores atuais. Dentro de uma série, CSV e Excel exportam o histórico completo do indicador. As antigas telas de comparação e mapa foram removidas. A consulta de comparação continua disponível na API.

## API

Exemplos de GET na origem do servidor

```text
/api/v1/catalogo
/api/v1/panorama?localidade=1400100
/api/v1/indicadores?localidade=14&q=populacao&periodo=2022&inicio=0&limite=25
/api/v1/serie?indicador=48985&localidade=14
/api/v1/comparacao?indicador=pib&periodo=2023&municipios=1400100,1400027&formato=xlsx
```

O catálogo contém metadados locais e períodos comparáveis. Para indicadores, omitir periodo seleciona o resultado mais recente de cada série. A paginação começa em zero e limita cada resposta a 500 linhas. As exportações seguem os parâmetros da consulta, inclusive a paginação informada à API. Os formatos são json, csv e xlsx.

## Atualizar

Com a base inicial importada e a rede disponível, execute uma coleta pontual ou mantenha uma única instância do processo diário em outro terminal.

```bash
source .venv/bin/activate
python -m backend.importar --online
# Para agendar diariamente às 03h em America/Boa_Vista
python -m backend.atualizar
```

O processo diário precisa permanecer ativo. Ele não é iniciado pelo Uvicorn. As respostas recebidas são arquivadas em coletas por execução. Consulte importacao.log para identificar endpoints, falhas e publicações. O atualizador cobre as pesquisas e os indicadores da seleção inicial, inclusive as consultas por localidade do Censo escolar e do IDEB, e o período mais recente do PIB. A importação online atualiza o cache local em backend/complemento; sem rede, a importação offline reutiliza esse cache se existir. Novas pesquisas nacionais exigem revisão da seleção. A remoção de observações válidas bloqueia a publicação. Antes de aceitar uma revisão da fonte, inspecione as respostas e a diferença de cobertura. Não execute duas importações simultâneas. O ZIP original permanece intacto.

## Testes

Use o retrato do ZIP para as verificações de referência. Com o ambiente virtual ativo, execute os testes Python. Para o teste integrado do frontend use Node 22.13 ou superior compatível com jsdom.

```bash
python -m unittest -v
npm install --prefix tests
npm test
```

O teste da interface usa jsdom e chama o FastAPI por ASGI em memória. A suíte compara o inventário original, testa filtros, cobertura, formatos, simula falha de rede, reproduz a atualização e calcula contrastes. Não certifica conformidade WCAG. Consulte ACESSIBILIDADE.md para a revisão manual.

## Interface

A instalação local da [UI UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) está em web/.agents/skills/ui-ux-pro-max. O design system persistido fica em design-system/civitas. As decisões de pages/panorama.md prevalecem no painel. O AGENTS.md especifica o fluxo de revisão. A skill é local e não entra no Git. Para reinstalá-la em outra máquina e consultar as diretrizes, execute na raiz do projeto.

```bash
(cd web && npx uipro-cli init --ai codex)
python web/.agents/skills/ui-ux-pro-max/scripts/search.py "keyboard focus" --domain ux
```
