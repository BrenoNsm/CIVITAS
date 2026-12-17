# FNDE — API OData e arquivos

## SIOPE: API candidata a validação

Documentação oficial:
https://www.fnde.gov.br/olinda-ide/servico/DADOS_ABERTOS_SIOPE/versao/v1/aplicacao#!/recursos

Base:
https://www.fnde.gov.br/olinda-ide/servico/DADOS_ABERTOS_SIOPE/versao/v1/odata

Recursos identificados em https://github.com/StrategicProjects/tesouror/blob/main/R/siope.R (referência externa, não documentação oficial). Confirmar nomes, tipos e parâmetros na documentação/metadados reais.

| Recurso | Dados | Parâmetros candidatos |
|---|---|---|
| Dados_Gerais_Siope | Dados gerais | Ano_Consulta, Num_Peri, Sig_UF |
| Despesas_Siope | Despesas | mesmos |
| Despesas_Funcao_Educacao_Siope | Despesas por função | mesmos |
| Indicadores_Siope | Indicadores | mesmos |
| Receita_Siope | Receitas | mesmos |
| Informacoes_Complementares_Siope | Informações complementares | mesmos |
| Remuneracao_Siope | Remuneração | Ano_Declaracao, Num_Peri, Mes_Exercicio, Sig_UF |
| Dados_Gerais_Siope_Dados_Responsaveis | Responsáveis | Ano_Consulta, Num_Peri, Sig_UF |

Priorizar os seis recursos agregados, não importar remuneração individual ou dados de responsáveis por padrão. O período é candidato a bimestre 1–6. Verificar se valores são acumulados.

### Testes reais

    BASE='https://www.fnde.gov.br/olinda-ide/servico/DADOS_ABERTOS_SIOPE/versao/v1/odata'
    curl -i --max-time 30 "$BASE/\$metadata"
    curl -i -G --max-time 60 \
      "$BASE/Indicadores_Siope(Ano_Consulta=@Ano_Consulta,Num_Peri=@Num_Peri,Sig_UF=@Sig_UF)" \
      --data-urlencode '@Ano_Consulta=2024' \
      --data-urlencode '@Num_Peri=6' \
      --data-urlencode "@Sig_UF='RR'" \
      --data-urlencode '$format=json' \
      --data-urlencode '$top=10'

Repetir para Receita_Siope e Despesas_Siope somente após conferir contrato. Em OData o JSON pode conter value e @odata.nextLink; conferir o formato real. Usar $top/$skip ou nextLink quando suportado, com ordenação estável, limite seguro e deduplicação. Registrar URL, status, content-type, estrutura, campos e linhas de amostra sem informações pessoais. HTTP 200 com HTML não é sucesso.

Ao identificar o campo municipal, mapear para código IBGE canônico de sete dígitos pelo cadastro local. Algumas integrações podem receber código de seis dígitos; não remover ou adicionar dígito sem validar. Distinguir rede estadual e municipal, ente declarante, período e tipo de valor.

## FUNDEB: matrículas

Rota candidata identificada em https://rdrr.io/cran/educabR/src/R/get-fundeb.R :

    BASE='https://www.fnde.gov.br/olinda-ide/servico/FUNDEB_Matriculas/versao/v1/odata'
    curl -i --max-time 30 "$BASE/\$metadata"
    curl -i -G --max-time 60 "$BASE/FUNDEBMatriculas" \
      --data-urlencode '$format=json' \
      --data-urlencode '$top=10'

Após obter o esquema, identificar nomes/tipos reais de exercício, UF, município, matrícula, etapa e rede. Não inventar parâmetros. Distinguir as matrículas de financiamento e as do Censo Escolar.

## Catálogos de arquivos e consultas

Plataforma Antonieta de Barros: https://www.fnde.gov.br/plataforma-antonieta-de-barros/
Catálogo de programas: https://www.fnde.gov.br/plataforma-antonieta-de-barros/programas-e-acoes/programas/visualizar

| Chave | Página oficial | Conteúdo |
|---|---|---|
| fnde_pnae | https://www.fnde.gov.br/plataforma-antonieta-de-barros/dados/produtos-de-dados/visualizar/82 | Repasses, alunos e escolas atendidas |
| fnde_pnate | https://www.fnde.gov.br/plataforma-antonieta-de-barros/dados/produtos-de-dados/visualizar/56 | Repasses do transporte escolar |
| fnde_pdde_execucao | https://www.fnde.gov.br/plataforma-antonieta-de-barros/dados/produtos-de-dados/visualizar/66 | Execução financeira PDDE |
| fnde_pdde_contas | https://www.fnde.gov.br/plataforma-antonieta-de-barros/dados/produtos-de-dados/visualizar/59 | Prestação de contas PDDE |
| fnde_sigef | https://www.fnde.gov.br/sigefweb/index.php/liberacoes | Consulta de liberações |
| fnde_pdde_info | https://webservice.fnde.gov.br/pddeinfo/ | Consulta de atendimento |

O produto PNAE 82 identifica um artefato de exportação chamado PNAE_Repasses_Alunos_Escolas_Atendidas.txt.gz. O endereço efetivo de download não foi confirmado; não montar URL a partir do nome.

### Descobrir o endereço efetivo de download (inclusive aplicações dinâmicas)

1. Abrir o produto oficial e verificar licença, descrição, data de publicação e opções de exportação. Tentar extração estática de anchors primeiro.
2. Se necessário, usar browser normal com DevTools > Network, habilitar Preserve log e limpar a lista de requisições. Selecionar Fetch/XHR e Doc/Other. Clicar no botão de download/exportação disponibilizado pela própria plataforma.
3. Identificar a requisição pública associada (não confundir com chamadas de telemetria). Anotar URL e método, query/body necessários, tipo de resposta, redirecionamento, Content-Disposition, status e se há geração de exportação em etapa separada. Remover cookies, tokens e cabeçalhos sensíveis de HAR ou logs; não persistir URLs assinadas temporárias como permanentes.
4. Se a resposta JSON listar arquivos ou fornecer link público, registrar a sequência de resolução e obter o URL novo a cada execução. Se houver contrato público de exportação, implementá-lo; caso contrário, usar apenas a opção pública oferecida pela interface e somente se automação permitida. Não contornar captcha, login, bloqueio ou limite. Se não for automatizável, registrar pendência, permitir importação manual com proveniência e não inventar rota.
5. Reproduzir uma requisição mínima no Debian/Docker, somente com parâmetros públicos, e verificar conteúdo real (CSV/ZIP/GZ etc.). Se HTTP 403/429, classificar e fazer backoff ou parar, sem evasão.
6. Criar adaptador de descoberta por produto, que revalide o catálogo e obtenha o endereço atual, sem depender de links expirados. Registrar evidência de resolução, data, nome original e hash. Evitar iniciar exportações duplicadas ou polling excessivo.
7. Validar e mapear esquema e filtros de RR. Repasses devem preservar exercício, competência, programa, ente/beneficiário, tipo de lançamento e valor. Não somar acumulados mensais como se fossem parcelas independentes. Prestação de contas é outra dimensão.

## Portal de Dados Abertos (metacatálogo)

Documentação: https://dados.gov.br/swagger-ui/index.html
OpenAPI candidato: https://dados.gov.br/v3/api-docs
Base candidata: https://dados.gov.br/dados/api/publico/
Organização FNDE: https://dados.gov.br/dados/organizacoes/visualizar/fundo-nacional-de-desenvolvimento-da-educacao

Consultar o Swagger para métodos, parâmetros e autenticação; exemplos de GET candidatos: /organizacao?pagina=1, /conjuntos-dados?pagina=1&isPrivado=false, /conjuntos-dados/{id}, /conjuntos-dados/{id}/tag, /conjuntos-dados/formatos. Identificar o ID de INEP/FNDE e selecionar recursos/distribuições oficiais. Não interpretar metadados como observações.
