# Changelog

## 2026-11-29 — componentes nativos e compatibilidade com Herdr 0.1.18

- Files, Changes, cabeçalhos de painéis e status passam a usar os componentes nativos do app, recebendo suas correções sem reinstalar o tema. O pacote gera quatro mods próprios em vez de oito; clones antigos não são apagados.
- Modos compacto/detalhado, conectores, splits, ícones, toggles e tema preservados.
- Rolagem suave com limiar/intervalo, acompanhamento da aba ativa e proteção de preferências inválidas.
- Títulos de conversas em abas criadas pelo menu, nomes manuais de painéis e preservação de emojis/títulos entre colchetes.
- Pinagem de agentes nativa com migração dos pins locais; agentes vistos deixam Done; subagentes mantidos conservam seu estado e não aparecem duplicados.
- Sidebar usa leituras de refs/diffs Git em vez de status completo, com concorrência limitada, pausa quando inativa e cancelamento de observadores sem uso.
- Regras comuns de apresentação em um módulo próprio; dependências Noctua reduzidas a 46 entradas verificadas. Versão mínima do app: 0.1.18.
- Instalador, testes e documentação atualizados; validação com App 0.1.18 e Core 0.1.22. Estado de sessões e configurações pessoais continuam fora do repositório.

## 2026-11-07 — mensagens automáticas do core

- O instalador passa a definir `notes = false` em toda instalação, inclusive quando a configuração anterior está `true`.
- Preserva outras opções, comentários e permissões do TOML; cria o arquivo se necessário e mantém inalterado quando já está desativado.
- Backup da configuração anterior e destino do core registrados no manifesto, com dry run e opção `--core-home` para instalações isoladas.
- Validação de TOML com a biblioteca padrão; Python mínimo atualizado para 3.11.
- Testes de preservação, reinstalação, backup, permissões, dry run e rejeição de configuração inválida ou links simbólicos antes de gravar os destinos.

## 2026-11-06 — navegação detalhada e nomes de sessão

- Visão detalhada com toggle, spaces em acordeões e abas agrupadas por seus splits, sempre com ícones.
- Recuo reduzido, conectores arredondados e marcadores verticais de tamanho fixo, sem contorno retangular.
- Toggle junto a Machines para mostrar/ocultar Agents e Idle com persistência nativa.
- Nome do space e subtítulo de sessão em Agents, sem numeração automática para desempate.
- Nomes de sessão na visão detalhada, mantendo fallback de programa/shell e nomes manuais.
- Integração opcional de título para AGY, com backup e preservação das demais configurações; instruções de título para Codex.
- Instalador atualizado para reproduzir exatamente os oito mods atuais; os estados e dados privados do computador de origem ficam fora do pacote.
- Atribuição dos SVGs do Warp corrigida para AGPLv3, com a licença correspondente. Ausência de licença geral do Noctua explicitamente mantida como pendência, sem tratá-la como resolvida pelo download separado.
- Notificações nativas e organização de spaces, abas e splits preservadas.
