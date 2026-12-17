# INEP — fontes e obtenção de arquivos

O INEP publica arquivos oficiais; não foi identificada uma API REST geral equivalente à API de Agregados do IBGE. O coletor deve descobrir e baixar as distribuições oficiais, não inventar uma API.

## Inventário

| Chave | Catálogo oficial | Conteúdo |
|---|---|---|
| inep_censo_escolar | https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/microdados/censo-escolar | Escolas, matrículas, etapas, docentes e infraestrutura por edição; catálogo 1995–2025 no levantamento |
| inep_ideb | https://www.gov.br/inep/pt-br/areas-de-atuacao/pesquisas-estatisticas-e-indicadores/ideb/resultados/2005-2025 | IDEB, componente de rendimento e proficiência conforme edição, por escola, município e outras abrangências |
| inep_saeb | https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/microdados/saeb | Avaliação e aprendizagem |
| inep_sinopses | https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/sinopses-estatisticas/educacao-basica | Estatísticas consolidadas |
| inep_indicadores | https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/indicadores-educacionais | Rendimento, distorção idade-série, formação docente, esforço docente e outros |
| inep_microdados | https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/microdados | Catálogo geral de pesquisas |

## Rotas diretas candidatas

As URLs abaixo são exemplos encontrados em referências, não garantias de resposta HTTP 200. Não gerar automaticamente URLs históricas ou futuras como se fossem oficiais.

* Censo 2024: https://download.inep.gov.br/dados_abertos/microdados_censo_escolar_2024.zip
* Censo 2025 (variação do nome a conferir no catálogo): https://download.inep.gov.br/dados_abertos/microdados_censo_escolar_2025_.zip
* IDEB 2023, anos iniciais municipais: https://download.inep.gov.br/ideb/resultados/divulgacao_anos_iniciais_municipios_2023.xlsx
* IDEB 2023, anos finais municipais: https://download.inep.gov.br/ideb/resultados/divulgacao_anos_finais_municipios_2023.xlsx
* IDEB 2023, ensino médio municipal: https://download.inep.gov.br/ideb/resultados/divulgacao_ensino_medio_municipios_2023.xlsx
* ICG 2024, escolas: https://download.inep.gov.br/informacoes_estatisticas/indicadores_educacionais/2024/ICG_2024_ESCOLAS.zip

Referência de implementação do padrão IDEB (não oficial): https://github.com/SidneyBissoli/educabR/blob/main/R/get-ideb.R . Extensões e nomes variam por edição e nível.

## Algoritmo de descoberta

1. GET no catálogo, com timeout, respeito a robots/termos e limitação de frequência.
2. Parsear HTML com BeautifulSoup/lxml ou HTMLParser; coletar links no conteúdo principal e resolver links relativos com urljoin. Guardar texto da âncora, título/seção, ano, URL de origem.
3. Selecionar distribuições ZIP, CSV, XLSX, XLS, ODS, TXT/GZ e páginas oficiais intermediárias relacionadas ao tema. Não confundir notas técnicas e dicionários com dados; manter ambos classificados.
4. Para indicadores educacionais, seguir páginas de cada indicador e seus anos; para IDEB, também arquivos por etapa/abrangência e páginas de edição. Não fazer crawl indiscriminado; usar profundidade limitada, conjunto de URLs já visitadas e domínios oficiais permitidos.
5. Se HTML não contiver links, usar a página renderizada e observar requisições públicas da interface (ver 02_FNDE.md), sem tentar contornar eventuais controles.
6. Gerar inventário candidato e verificar uma pequena amostra real. HEAD é opcional; alguns servidores recusam HEAD mas aceitam GET. Para arquivos grandes usar GET com Range quando suportado, interrompendo o recebimento se o servidor ignorar Range.
7. Baixar somente arquivos escolhidos; validar assinatura, tamanho, hash e conteúdo antes de importar. ZIP pode conter documentação, planilhas e mais de um CSV; processar o dicionário da mesma edição.
8. Fazer mapeamento de esquema por ano. No Censo, procurar no dicionário campos como CO_UF, CO_MUNICIPIO, CO_ENTIDADE, TP_DEPENDENCIA e contagens QT_MAT_*; não assumir a existência ou semântica de cada campo em todas as edições.

## Teste de catálogo e download

    python3 scripts/descobrir_links.py inep_censo_escolar
    python3 scripts/descobrir_links.py inep_ideb
    curl -IL --max-time 30 'https://download.inep.gov.br/dados_abertos/microdados_censo_escolar_2024.zip'

Exemplo de download completo, após confirmar a distribuição no catálogo (pode ser grande):

    curl -fL --connect-timeout 20 --max-time 1800 --retry 2 \
      'https://download.inep.gov.br/dados_abertos/microdados_censo_escolar_2024.zip' \
      -o censo_2024.zip.part
    unzip -t censo_2024.zip.part && mv censo_2024.zip.part censo_2024.zip
    sha256sum censo_2024.zip

## Escopo de ingestão piloto

Censo 2024; filtrar UF 14 após a leitura, e verificar os códigos dos 15 municípios com o catálogo IBGE existente. Caroebe 1400233 é o piloto. Preservar código de escola (INEP), ano, rede administrativa, unidade, etapa, metodologia e granularidade. Não somar categorias sobrepostas ou tratar matrículas como pessoas únicas. Evitar importar informações pessoais; limitar às estatísticas e dimensões necessárias.
