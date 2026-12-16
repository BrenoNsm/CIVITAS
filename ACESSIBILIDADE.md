# Revisão de acessibilidade

Meta WCAG 2.2 AA. A revisão manual do código verificou o link de salto, os rótulos dos filtros, a ordem dos temas, os botões nativos com estado de seleção, o foco indicado por contorno e a abertura das séries com aria-expanded. Os valores são legíveis na tabela sem depender das barras. Não há animações.

Os cartões de resultado mantêm botão nativo com aria-expanded, título e valor em texto legível. A variação usa seta e sinal além da cor; o minigráfico é decorativo (aria-hidden) e a informação numérica está no valor e na variação textual. Os grupos têm cabeçalhos h3, contagem em texto e botões Minimizar/Mostrar com aria-expanded e aria-controls; o conteúdo recolhido usa o atributo hidden. A busca por área temática usa label associada, role=combobox, aria-expanded, aria-activedescendant e lista role=listbox com opções role=option/aria-selected; setas percorrem sugestões, Enter escolhe e Escape fecha. O botão Limpar tem rótulo textual.

Os testes verificam contrastes de cores, rótulos, ausência de ordem de tabulação positiva e ocultação de ícones decorativos. Permanecem pendentes os testes em navegador real.

- Navegar com Tab e Shift+Tab desde o link de salto. Testar Enter na busca, Espaço nos temas, série, fontes e paginação.
- Com NVDA ou Orca, conferir a leitura dos resultados, seleção do tema e cabeçalhos da tabela.
- Conferir zoom de 200% e 400%, largura de 320 px, nomes longos de indicadores e notas de fonte.
- Verificar alto contraste, mensagens sem resultados e recuperação de falha da API.
