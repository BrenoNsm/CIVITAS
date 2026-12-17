# CIVITAS — Inventário de fontes educacionais (INEP e FNDE)

Guia de implementação para ampliar a base de dados de Roraima e seus 15 municípios. Levantamento de 17/12/2026. Não contém dados fictícios, microdados nacionais ou credenciais. Não substitui uma validação de rede no Debian/Docker do projeto.

## Como usar com o Codex

1. Extraia esta pasta na raiz do repositório CIVITAS (ou em docs/inventario_educacao).
2. Abra PROMPT_CODEX.md e envie seu conteúdo ao Codex.
3. Peça que o Codex leia os arquivos abaixo, examine o código existente e execute a etapa de descoberta e teste real antes de integrar.
4. Revise os contratos e os resultados de uma coleta piloto de RR antes de habilitar o agendamento.

| Arquivo | Conteúdo |
|---|---|
| PROMPT_CODEX.md | Instruções e critérios de aceite para implementar |
| fontes.json | Cadastro inicial legível por máquina |
| docs/01_INEP.md | Catálogos, downloads e descoberta de arquivos |
| docs/02_FNDE.md | API OData, produtos, testes e descoberta dinâmica |
| docs/03_AUTOMACAO.md | Estratégia de armazenamento, atualização e cruzamentos |
| scripts/descobrir_links.py | Utilitário inicial para extrair links públicos dos catálogos HTML |
| tests/test_descobrir_links.py | Testes locais de extração, sem rede |

## Estado das fontes

* **Catálogo identificado**: endereço oficial localizado; não significa que cada download foi testado.
* **Rota candidata**: endereço/contrato encontrado em referência de integração; exige confirmação por GET e validação do conteúdo.
* **Validada**: somente após resposta real, estrutura conferida e evidência persistida. Nenhuma rota recebeu este selo neste pacote.

O script auxilia na descoberta de links estáticos; não executa os downloads dos arquivos de dados e não acessa páginas renderizadas por JavaScript. Para isso, siga os contratos de automação e descoberta dinâmica.

## Testes locais do utilitário

    python3 -m unittest discover -s tests -v

## Descoberta inicial (execute no seu ambiente conectado)

    python3 scripts/descobrir_links.py inep_censo_escolar > censo_links.json
    python3 scripts/descobrir_links.py inep_ideb > ideb_links.json
    python3 scripts/descobrir_links.py fnde_pnae > pnae_links.json

O script gera inventário, não simula resultados. Se a rede falhar ou o catálogo for dinâmico, isso será registrado no resultado e sinalizado pelo código de saída.
