# Prompt para o Codex

Você está trabalhando no repositório CIVITAS, que já possui coleta de dados IBGE e armazenamento em PostgreSQL, com interface e assistente IA. Implemente uma integração incremental para INEP e FNDE, sem quebrar o que já funciona. Leia o README desta pasta, fontes.json e docs/01_INEP.md, docs/02_FNDE.md e docs/03_AUTOMACAO.md.

## Fase A — descoberta e validação real (antes de codificar contratos definitivos)

1. Inspecione os modelos, migrações, comandos, serviços, testes, Docker e configuração atuais. Faça um plano de mudanças compatível.
2. Para INEP, execute a descoberta dos catálogos oficiais com o utilitário fornecido, ou implemente um adaptador melhor. Siga as páginas internas oficiais quando relevante, extraia o endereço efetivo de cada distribuição, classifique arquivos e dicionários e valide os contratos reais de Censo Escolar, IDEB, SAEB, sinopses e indicadores educacionais. Não assuma extensão, ano ou padrão de URL.
3. Para FNDE, abra as páginas oficiais de documentação Olinda e consulte $metadata. Execute amostras GET reais para SIOPE e FUNDEB, confirme parâmetros, paginação, filtros, códigos de município e esquema. Para PNAE, PNATE, PDDE e demais produtos, descubra a rota de exportação/download real a partir do catálogo público, seguindo as instruções de descoberta estática/dinâmica. Se a página usar uma chamada pública dinâmica, documente o método, parâmetros e sequência de resolução; não use segredos, não contorne controles de acesso, nem invente endpoints.
4. Crie docs/INVENTARIO_EDUCACAO_VALIDADO.md no repositório com URL de catálogo, URL efetiva ou estratégia de resolução, data/hora, nível de confirmação, parâmetros, amostra de esquema, formato e status de cada recurso. Diferencie catálogo identificado de download/consulta efetivamente validado. Se a rede do Codex não permitir testes, forneça comandos de verificação para o Debian do usuário e marque fontes como pendentes. Não substitua respostas oficiais por dados de demonstração.

## Fase B — integração piloto

Implemente primeiro INEP Censo Escolar 2024 para RR e FNDE SIOPE Indicadores 2024/6 para RR, se validados. Se alguma fonte estiver indisponível, implemente apenas a parte verificável (sem falsificar registros) e apresente evidências do bloqueio. Adicione abstrações reutilizáveis para os demais recursos e registre-os no catálogo; não declare concluídos adaptadores não testados.

Reutilize PostgreSQL, dimensões IBGE, cobertura e revisões existentes; criar modelos específicos apenas quando necessário para preservar granularidade. Gerar migrações aditivas, sem destruir banco ou volume. Separar catálogo, arquivos brutos e dados normalizados. Processar arquivos em streaming/chunks, preservar fontes e dicionários, usar hash e verificação condicional, cache local e checkpoints. Evitar downloads e requisições duplicados. Permitir revalidação explícita. Sem persistir PII desnecessária. Não confundir matrículas com pessoas únicas ou indicadores acumulados com fluxos.

Disponibilize comandos de catálogo, validação, coleta e reprocessamento local; faça testes reais (opt-in), testes unitários e de regressão. Inclua métricas de requisições, downloads, linhas recebidas/criadas/atualizadas/reutilizadas, falhas e cobertura. Expor no frontend somente fontes efetivamente coletadas, com período e unidade e links oficiais; mantenha as categorias atuais e a IA limitada ao escopo CIVITAS. Não habilite scheduler automático até os pilotos estarem validados; depois ofereça tarefas configuráveis e desligadas por padrão.

## Entrega

- Código, migrações, testes, documentação do contrato validado e dos comandos reais.
- Evidência de uma coleta piloto por fonte disponível, com amostra de Caroebe (1400233) e escopo RR quando aplicável.
- Repetição com zero requisições externas de dados dentro da validade; teste de lacuna e reuso de arquivos.
- Relatório indicando fontes validadas, pendentes e motivo, sem alegar sucesso se houver falha. Atualize o estado do projeto.
- Preserve o sistema IBGE e o volume do PostgreSQL. Não faça deploy nem coleta histórica nacional integral sem aprovação.

Depois dos pilotos, propor expansão por etapas: IDEB, FUNDEB, PNAE, PNATE, PDDE, SAEB, sinopses e demais indicadores. Use os critérios de aceite de docs/03_AUTOMACAO.md.
