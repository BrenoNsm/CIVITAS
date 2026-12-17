# Revisão de acessibilidade

Meta WCAG 2.2 AA. A revisão manual do código verificou o link de salto, os rótulos dos filtros, a ordem dos temas, os botões nativos com estado de seleção, o foco indicado por contorno e a abertura das séries com aria-expanded. Os valores são legíveis na tabela sem depender das barras. Não há animações.

Os cartões de resultado mantêm botão nativo com aria-expanded, título e valor em texto legível. A variação usa seta e sinal além da cor; o minigráfico é decorativo (aria-hidden) e a informação numérica está no valor e na variação textual. Os grupos têm cabeçalhos h3, contagem em texto e botões Minimizar/Mostrar com aria-expanded e aria-controls; o conteúdo recolhido usa o atributo hidden. A busca por área temática usa label associada, role=combobox, aria-expanded, aria-activedescendant e lista role=listbox com opções role=option/aria-selected; setas percorrem sugestões, Enter escolhe e Escape fecha. O botão Limpar tem rótulo textual.

O cabeçalho usa uma imagem com alt "CIVITAS" e favicon próprio. O chat da Clara é um botão flutuante com aria-expanded que abre um painel role=dialog, aria-labelledby e foco inicial no campo de mensagem. O painel fecha com Escape ou com o botão Fechar de rótulo textual, devolvendo o foco ao botão de abertura; ao abrir um link para cartão, o foco vai para o cartão aberto. O histórico usa role=log e aria-live=polite, o carregamento usa role=status, erros usam role=alert e os ícones são decorativos. O campo de mensagem tem label visível, aceita Shift+Enter para nova linha, ignora Enter durante composição IME e o botão Enviar tem rótulo acessível. As sugestões e os links são botões/âncoras nativos com foco visível e alvos de 44 px ou mais.

Os testes verificam contrastes de cores, rótulos, ausência de ordem de tabulação positiva, ocultação de ícones decorativos e o fluxo básico do chat em jsdom. Permanecem pendentes os testes em navegador real.

- Navegar com Tab e Shift+Tab desde o link de salto. Testar Enter na busca, Espaço nos temas, série, fontes e paginação.
- Com NVDA ou Orca, conferir a leitura dos resultados, seleção do tema e cabeçalhos da tabela.
- Conferir zoom de 200% e 400%, largura de 320 px, nomes longos de indicadores e notas de fonte.
- Verificar alto contraste, mensagens sem resultados e recuperação de falha da API.

Os grupos IDEB e Censo Escolar usam a mesma busca rotulada e os filtros de localidade e período da área Educação. A paginação tem botões Anterior/Próxima; valores ausentes são apresentados em texto e os links de proveniência têm nome visível. Revisar em navegador real a ordem de Tab, zoom de 200% e 400% e a grade em 320 px.
