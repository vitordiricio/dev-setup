# dev-setup

Ambiente de desenvolvimento em um comando, para Linux e macOS: terminal, fontes, prompt Starship com as contas logadas de cada CLI, ble.sh, atuin e o Herdr App com o tema herdr-warp.

## Máquina nova: um comando

`setup.sh` identifica o sistema (Linux ou macOS), prepara o terminal inteiro e instala o Herdr com o tema herdr-warp:

```sh
git clone https://github.com/vitordiricio/dev-setup.git
cd dev-setup
./setup.sh            # no Linux, ./setup.sh --resume inclui a recuperação de conversas
```

| Etapa | Linux | macOS |
| --- | --- | --- |
| Pacotes | apt (pede sudo): `curl git jq python3 fontconfig eza ghostty` | Homebrew (instala se faltar): `bash coreutils jq git python eza starship` e os casks `font-jetbrains-mono-nerd-font ghostty` |
| Starship | instalador oficial em `~/.local/bin` | Homebrew |
| JetBrainsMono Nerd Font | última release em `~/.local/share/fonts` | cask, em `~/Library/Fonts` |
| [`dotfiles/`](dotfiles/) | `starship.toml`, `prompt-account` e `prompt-git-status` (contas logadas e status Git em palavras), config do Ghostty e a fonte `PromptIcons` (ícones Resend, Neon e Clerk) | igual |
| Autossugestão e cores ao digitar | [ble.sh](https://github.com/akinomyoga/ble.sh) em `~/.local/share/blesh`, com `dotfiles/blesh/init.sh` | plugins `zsh-autosuggestions` e `zsh-syntax-highlighting` (ou ble.sh, se o shell for bash) |
| Histórico | [atuin](https://atuin.sh) em `~/.atuin` (Ctrl+R e seta para cima), com `dotfiles/atuin/config.toml`; na primeira vez importa o histórico existente | igual |
| Shell | bloco `# >>> dev-setup >>>` no `~/.bashrc`, que carrega `~/.config/dev-setup/rc.sh` | no `~/.zshrc` (ou `~/.bashrc` se o shell for bash) |
| Herdr | instalador oficial do App (e do core, se faltar), depois `scripts/install.sh --ctrl-v`; ativa o layout se o Herdr estiver aberto, senão mostra o comando | igual; Apple Silicon apenas, e sem `--resume` |

Opções: `--no-ghostty` (não instala nem configura o Ghostty: o prompt funciona em qualquer terminal com a Nerd Font), `--no-packages` (sem apt/Homebrew), `--only-dotfiles`. As demais vão para `scripts/install.sh` (instalador do tema, abaixo). Pode rodar de novo: instala só o que falta e guarda como `*.bak-<data>` qualquer config que substituir.

O histórico do atuin fica só na máquina; para levá-lo entre máquinas, `atuin register` (na primeira) e `atuin login` (nas outras) ativam a sincronização criptografada.

Para levar ajustes desta máquina para o repo: `./setup.sh --save-dotfiles`, revise o `git diff` e faça commit.

## Tema herdr-warp para o Herdr

Interface inspirada no Warp Gruvbox para o [Herdr App](https://github.com/herdrdev/herdr-app), com sidebar detalhada e recuperação opcional de conversas após reiniciar o Linux.

O pacote usa layouts e mods públicos do Herdr. Não modifica o binário, o core nem o código dos CLIs. **Não depende do Noctua**: os módulos de apresentação são mantidos neste repositório; Files, Changes, menus, cabeçalhos e notificações continuam nativos.

### Aparência e navegação

- Roboto na interface; no terminal, Herdr Prompt Mono (JetBrainsMono Nerd Font Bold com os ícones Resend, Neon e Clerk, porque o Herdr usa uma única fonte por terminal), tamanho-base 13 e opacidade interna de 84%.
- Paleta Gruvbox, sidebar com space como título e conversa/programa como subtítulo.
- Visão detalhada opcional: uma ramificação por aba real, com seus splits em linhas verticais e ícones próprios. Marcador de altura fixa, laranja na seleção, sem contorno retangular.
- Nomes manuais preservados. Terminais ociosos mostram `bash`, `zsh` etc.; Agents usa space e nome da conversa, sem numeração automática.
- Toggles discretos para detalhes e para Agents/Idle. Pins nativos de agentes, agrupamento de worktrees e contagens Git.
- Barra inferior de pasta/branch oculta; Ctrl+V opcional. Os demais atalhos e o zoom pessoal são preservados.
- Toda instalação define `notes = false`, preservando o restante da configuração do core. Não reativa mensagens automáticas aos agentes.

### Instalação

Requer Python 3.11+, Herdr App **0.1.18+** e Git. As fontes (Roboto e Herdr Prompt Mono) e suas licenças estão incluídas. A instalação da interface funciona sem downloads adicionais.

```sh
git clone https://github.com/vitordiricio/dev-setup.git
cd dev-setup
./scripts/install.sh --dry-run
./scripts/install.sh --ctrl-v --activate
```

Para também ativar a recuperação de conversas locais de Claude Code, Codex e Antigravity:

```sh
./scripts/install.sh --resume --ctrl-v --activate
```

`--resume` é opt-in e exige **Linux, Bash interativo e Core 0.1.22+**. Veja [como funciona e seus limites](docs/recovery.md). Instalar apenas o visual não configura hooks dos CLIs.

O instalador prepara os arquivos em uma pasta temporária e cria backup antes das substituições, em `~/.config/herdr-app/backups/herdr-warp-<data>/`. Não apaga mods antigos nem altera os componentes nativos. Não reinicia o core ou os agentes.

Destinos:

| Opção | Padrão |
| --- | --- |
| `--home` | `$HERDR_APP_HOME` ou `~/.config/herdr-app` |
| `--core-home` | `${XDG_CONFIG_HOME:-~/.config}/herdr-core` |
| `--user-home` | Home do usuário; usada por `--resume` para Bash e configs dos CLIs |

Para um teste isolado, informe **todos os destinos aplicáveis**. `--home` sozinho não muda o destino do core nem dos CLIs. `--dry-run` não escreve nos destinos, incluindo com `--resume`.

Ativação posterior: `herdr-app do layout.switch --name warp-gruvbox`.

### Atualizações e compatibilidade

Os módulos em [`mods/`](mods/) e helpers em [`lib/`](lib/) substituem a antiga geração a partir do Noctua. O instalador inclui os helpers dentro de cada mod, respeitando o isolamento do Herdr. Existe somente uma fonte editável de cada helper no repositório. A composição está em [`layouts/warp-gruvbox.json`](layouts/warp-gruvbox.json).

Files, Changes, cabeçalhos, menus, notificações e o terminal acompanham diretamente o Herdr instalado. Os módulos próprios usam APIs públicas para apresentar espaços, abas e agentes; não implementam outro modelo de sessões. Mudanças nessas APIs podem exigir manutenção.

O [workflow de compatibilidade](.github/workflows/compatibility.yml) executa em pushes, PRs, manualmente e semanalmente. Ele verifica testes Python/JS, variáveis indefinidas, empacotamento, os cinco mods no runtime nativo e recuperação em um core isolado com CLI falso. Testa tanto o artefato de referência quanto a última versão oficial, conferindo SHA256 antes de executá-los. **Detecta incompatibilidades; não atualiza nem corrige sua máquina automaticamente.**

Versões de referência e origem dos artefatos: [`compatibility.json`](compatibility.json). Validação local desta mudança: App 0.1.18, Core 0.1.22; Claude Code 2.1.332, Codex 0.172.0 e AGY 1.5.20. O teste de reboot usa identidade de boot simulada em core separado; não há promessa de teste físico de desligamento.

```sh
python3 -m unittest discover -s tests -v
npm ci --ignore-scripts
npm run lint
npm test
python3 scripts/check_compatibility.py --native --api ~/.config/herdr-app/herdr.d.ts
# Opcional: teste de captura/recuperação; requer hc, usa somente core temporário.
python3 tests/integration_recovery.py
```

Confira também os caminhos assíncronos na janela: `herdr-app check` não executa todos os estados posteriores de um mod.

### Dados, limites e reversão

Este repositório não inclui conversas, nomes de spaces, histórico, diretórios pessoais, credenciais ou preferências da máquina. `settings.json`, `view.json`, `shared.json`, `data/` e backups não são distribuídos. A recuperação guarda metadados **somente no computador**, com permissões restritas. Não lê transcrições, não envia prompts e não adiciona instruções de coordenação.

A opacidade de 84% é interna: não ativa blur ou transparência da janela. Renderização de fontes e diferenças entre sistemas continuam dependendo do Herdr. Não é uma cópia idêntica ou um produto afiliado ao Warp.

Para voltar ao layout nativo: `herdr-app do layout.switch --name main`. Isso não desfaz hooks, atalhos ou `notes = false`.

O `manifest.json` de cada backup relaciona arquivos anteriores e novos. Restaure somente os necessários, conferindo alterações posteriores. A entrada `core` identifica o destino e a cópia anterior de `config.toml`; `previous: null` significa que ele não existia. Backups de `--resume` ficam na subpasta `resume/`, com manifesto próprio. A desativação e reversão da recuperação estão em [docs/recovery.md](docs/recovery.md).

Títulos internos de Codex/AGY continuam dependendo da publicação pelo CLI; a integração de títulos anterior permanece separada em [integrations/README.md](integrations/README.md).

Contribuições originais sob MIT. Código adaptado do Herdr, ícones Warp/Lucide e Roboto conservam suas licenças: [THIRD_PARTY.md](THIRD_PARTY.md).
