# CIVITAS
Se a skill UI UX Pro Max estiver ausente, reinstale-a conforme a seção Interface do README.md.
Antes de planejar, implementar ou revisar interfaces, leia web/.agents/skills/ui-ux-pro-max/SKILL.md e use scripts/search.py dessa instalação do Codex. Preserve design-system/civitas e aplique as decisões locais em pages/panorama.md. Teste navegação por teclado, contraste, zoom e telas pequenas. Não deduza disponibilidade local pelo catálogo. Preserve ZIP e respostas brutas. Rode python3 -m unittest antes da entrega.

O frontend em web/src consome a API FastAPI em backend/. Faça consultas e exportações no backend. Não envie a base inteira ao navegador. Consulte ACESSIBILIDADE.md e execute também npm test no ambiente virtual.
