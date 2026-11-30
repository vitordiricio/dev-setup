# Changelog

## 2026-11-30 — identidade dos agentes recuperados

- Inicia o CLI recuperado em um grupo próprio e transfere o foreground do TTY, preservando a detecção/status nativos do core. Devolve o foreground e os modos do terminal ao Bash ao sair.
- Adiciona identificação visual por processo exato para as sessões da versão anterior ainda abertas, sem reiniciar as conversas, confiar em títulos antigos ou inventar estados de trabalho.
- O teste isolado agora exige detecção do agente pelo core, preservação do status OSC durante a execução e retorno do foreground ao Bash. Testes de apresentação cobrem expiração da identidade e prioridade dos programas nativos.

## 2026-11-29 — módulos próprios e retomada opcional

- Remove a geração e o download de código Noctua. Layout declarativo e módulos próprios menores; barra de abas adaptada do Herdr Apache-2.0.
- Mantém Files, Changes, cabeçalhos e demais funcionalidades nos componentes nativos. Mantém detalhes, splits, títulos, pins, worktrees e controles da sidebar.
- Adiciona CI em push/PR, execução manual e semanal, com testes, lint, builds e checks nativos contra release de referência e release mais recente. Downloads oficiais validados por SHA256.
- Adiciona `--resume`: hooks silenciosos, metadados locais restritos, retomada por identificador em shells Bash recuperados depois de novo boot. Claude, Codex e Antigravity, sem prompts automáticos, alteração de permissões ou `hc send`.
- Integração Bash preserva callbacks existentes e usa Codex `--no-daemon` apenas em novos shells raiz do Herdr sem função/alias personalizado. Confiança dos dois hooks próprios via API oficial Codex, com backup e rollback em falha.
- Testa captura real e retomada em TTY com core exclusivo e CLI falso, simulando mudança de boot. Não foi realizado reboot físico.
