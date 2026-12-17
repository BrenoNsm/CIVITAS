# Contrato de automação e persistência

## 1. Inspeção inicial

Ler o repositório, modelos, comandos Django, configurações Docker, importadores e comandos IBGE existentes. Reutilizar as abstrações de fonte, catálogo, observação, cobertura, revisão e sincronização se compatíveis. Não remover a coleta IBGE, não trocar PostgreSQL, não resetar o volume. Migrações aditivas, transacionais e reversíveis.

## 2. Catálogo e evidências

Persistir por fonte: produtor, documentação, tipo, catálogo, identificador do recurso, URL descoberta, edição, período, abrangência, licença quando conhecida, status (identificado/candidato/validado/falha), data e método de descoberta, evidência técnica resumida e versão do esquema. Em arquivos: nome, tamanho, ETag, Last-Modified, hash SHA-256 e caminho de armazenamento de artefato. Em APIs: parâmetros canônicos, escopo, unidade/indicador e checkpoint de paginação.

Separar:
* catálogo: quais bases existem;
* distribuição: arquivo ou endpoint de determinada edição;
* dados brutos: resposta ou arquivo oficial imutável, com controle de espaço/retenção;
* normalizados: registros relacionais e indicadores no PostgreSQL;
* cobertura: quais recortes foram completos com êxito e quando;
* revisões: versões alteradas, preservando a anterior quando aplicável.

## 3. Fluxo de sincronização

1. Descobrir catálogos periodicamente; usar registro de últimas consultas e validação condicional (If-None-Match, If-Modified-Since) se suportada. Não confundir 304 com uma falha.
2. Classificar distribuições por base, ano, tema, etapa e granularidade. Selecionar somente o piloto ou escopo solicitado. Evitar meses/anos inexistentes.
3. Consultar cobertura local antes de acessar fonte. Se todos recortes completos e validade vigente, usar PostgreSQL, com zero requisições externas de dados. Catálogo e dados têm TTL independente.
4. Para arquivos que precisam de atualização, fazer GET em streaming, limitar tamanho, usar arquivo temporário .part e rename atômico. Guardar SHA-256, conteúdo e metadados. Mesmo hash => reutilizar, sem reimportar; hash novo => revisar e importar. ETag sozinho não substitui hash. Se a URL mudar, verificar identidade e conteúdo, não duplicar só por URL diferente.
5. Validar tipos de mídia e magic bytes: ZIP/XLSX/ODS, gzip, XLS, CSV/TXT. Rejeitar HTML de erro/challenge, arquivo truncado, esquema inesperado. Proteger extração contra zip-slip, symlinks, arquivos excessivos e taxa de expansão desproporcional; nunca executar macros.
6. Ler CSV em chunks, com encoding/separador derivados do dicionário/arquivo real; preservar zeros à esquerda. Para planilhas, localizar cabeçalho e abas pelo esquema. Mapear por edição; erros ficam em quarentena. Não converter valores sigilosos/ausentes em zero.
7. Filtrar RR (14), cruzar CO_MUNICIPIO com códigos IBGE, normalizar rede, etapa, unidade e granularidade, e persistir por upsert idempotente, com transação por lote. Para APIs consultar e persistir só o escopo faltante quando o contrato permitir.
8. Marcar cobertura completa apenas depois de validar e persistir todos os lotes/distribuições necessários. Resposta vazia pode significar ausência legítima ou erro: conferir antes de gravar cobertura. Checkpoint retomável. Nunca excluir série anterior se nova coleta falhar.
9. Classificar logs: DNS, timeout, HTTP 403/429, 404, schema inválido, incompleto, sem dados confirmado, sucesso. Respeitar Retry-After; backoff exponencial com jitter e número limitado de tentativas. Não logar credenciais ou payload pessoal.

Sugestão de cache inicial, ajustável: catálogos a cada 7 dias; dados fechados revalidar a cada 90 dias; exercício corrente a cada 7 dias (somente se fonte publicar). O usuário deve poder pedir revalidação explícita. Não deduzir imutabilidade a partir apenas do ano.

## 4. Cruzamentos

Chaves canônicas: código IBGE de 7 dígitos, código escola INEP (texto), ano/período, rede administrativa, etapa, unidade, fonte e recorte. Não igualar escola a ente financeiro sem tabela de correspondência. Usar CNPJ de entidade apenas se necessário e disponível oficialmente; não inferir associações por nome sem verificação.

- IBGE população de uma faixa etária + INEP matrículas compatíveis: razão de matrículas/população, explicitamente não taxa de cobertura de pessoas únicas sem metodologia adequada.
- SIOPE despesas educacionais + INEP matrículas: comparar gasto por matrícula somente com escopo, exercício, rede e conceito de despesa consistentes.
- IDEB + SIOPE: séries e correlações descritivas; não afirmar causalidade.
- PNAE repasses + alunos atendidos da mesma metodologia/período: valor por aluno.
- PNATE + dados compatíveis de transporte escolar: valores e atendimento.
- PDDE repasses/contas + escola/entidade mapeada.

## 5. Comandos sugeridos (a implementar, não existem necessariamente)

    python manage.py catalogar_educacao --fonte inep
    python manage.py catalogar_educacao --fonte fnde
    python manage.py validar_fonte_educacao --recurso inep_censo_escolar
    python manage.py sincronizar_educacao --fonte inep --recurso inep_censo_escolar --ano 2024 --uf 14
    python manage.py sincronizar_educacao --fonte fnde --recurso fnde_siope_indicadores --ano 2024 --bimestre 6 --uf 14

Usar nomes/flags existentes se equivalentes; documentar comandos reais. Modo --simular só deve descrever plano, sem representar dados oficiais nem marcar cobertura. --forcar revalida explicitamente.

## 6. Teste de aceite

- Catálogos reais consultados e URLs/evidências persistidas.
- Um piloto INEP Censo 2024 RR e um piloto FNDE SIOPE 2024/6 RR; se indisponível, declarar bloqueado com evidência e manter fonte desativada.
- Validar conteúdo com amostra oficial e código Caroebe 1400233; conferir município, ano, unidade e valor.
- Segunda execução dentro da validade e sem lacunas: zero requisições de dados e sem registros duplicados.
- Nova localidade/período: buscar somente lacunas quando API permitir; em arquivo nacional já baixado, reaproveitar bytes locais.
- Alteração real de fonte: preservar revisão e atualizar somente o necessário.
- Testes unitários com fixtures explicitamente sintéticas (somente em testes), testes de integração opt-in reais, testes de falha e retomada, e regressões IBGE.
- Validar após reinício de backend e banco. Sem apagar volume.
- Só expor nas views e na IA indicadores com fonte, período, unidade, recortes e evidência. Falta de informação deve ser explícita.
