# Changelog

## 2026-11-29 — módulos próprios e retomada opcional

- Remove a geração e o download de código Noctua. Layout declarativo e módulos próprios menores; barra de abas adaptada do Herdr Apache-2.0.
- Mantém Files, Changes, cabeçalhos e demais funcionalidades nos componentes nativos. Mantém detalhes, splits, títulos, pins, worktrees e controles da sidebar.
- Adiciona CI em push/PR, execução manual e semanal, com testes, lint, builds e checks nativos contra release de referência e release mais recente. Downloads oficiais validados por SHA256.
- Adiciona `--resume`: hooks silenciosos, metadados locais restritos, retomada por identificador em shells Bash recuperados depois de novo boot. Claude, Codex e Antigravity, sem prompts automáticos, alteração de permissões ou `hc send`.
- Integração Bash preserva callbacks existentes e usa Codex `--no-daemon` apenas em novos shells raiz do Herdr sem função/alias personalizado. Confiança dos dois hooks próprios via API oficial Codex, com backup e rollback em falha.
- Testa captura real e retomada em TTY com core exclusivo e CLI falso, simulando mudança de boot. Não foi realizado reboot físico.
