# Créditos e licenças

As contribuições originais de dev-setup (incluindo o tema herdr-warp) estão sob [MIT](LICENSE), copyright 2026 Vitor Diricio. Licenças de terceiros permanecem aplicáveis aos respectivos arquivos.

## Herdr

[Herdr App](https://github.com/herdrdev/herdr-app), Apache-2.0. `mods/warp-tabs/main.js` adapta o componente nativo `defaults/mods/tabs/main.js` do App 0.1.18. Regras de apresentação de nomes/status/rolagem em `lib/presentation.js` também adaptam esses componentes, com alterações desta personalização. Aviso: [Apache-2.0](licenses/Herdr-Apache-2.0.txt). Os pacotes instalados acompanham esse aviso.

Os outros módulos foram escritos para compor as APIs públicas do app. Files, Changes, pane, workspace-status, menus e assets nativos de programas são referenciados diretamente da instalação. O binário, core e seus assets não são redistribuídos.

## Noctua: referência histórica

[Noctua](https://github.com/othavi0/noctua-layout), de othavi0, serviu como base nas versões anteriores. Essa receita foi removida: a instalação atual não baixa, copia nem carrega código ou assets do Noctua. A única leitura de chave `noctua.*` migra pins antigos; não é uma dependência.

A revisão antiga `f42f701e85c3e99b04eca721a240144f8f67c9ef` não declarava licença geral. Este registro não concede permissões sobre contribuições antigas nem altera o histórico Git das versões anteriores. Paletas/algoritmos específicos do Noctua não integram os módulos atuais.

## Warp

[Warp](https://github.com/warpdotdev/warp), referência `f7fc2f2a08a3aa446baa23960710e630c5defd6e`. Os SVGs originais `assets/warp/terminal.svg` e `folder.svg` vêm de `app/assets/bundled/svg/`, sem modificação. A [política dessa revisão](https://github.com/warpdotdev/warp/blob/f7fc2f2a08a3aa446baa23960710e630c5defd6e/README.md#licensing) declara AGPLv3 para essa parte do repositório. Acompanham [AGPLv3](licenses/Warp-AGPL-3.0.txt), copyright 2020–2026 Denver Technologies, Inc.; não foram relicenciados como MIT.

Espaçamentos e proporções foram estudados em `vertical_tabs.rs`, `icon_with_status.rs` e componentes de tema/texto. O pacote não inclui esses componentes do Warp nem seu motor de terminal.

## Lucide e fontes

- `assets/lucide/`: SVGs obtidos diretamente do [Lucide](https://github.com/lucide-icons/lucide), no commit registrado em `compatibility.json`. [Licença ISC/MIT](assets/lucide/LICENSE), mantida integralmente e copiada para a instalação.
- `assets/own/detailed-view.svg` e `agents-toggle.svg`: desenhos originais, MIT.
- `fonts/`: Roboto original distribuída no Warp, sem modificações, SIL OFL 1.1. [Aviso](fonts/LICENSE-Roboto-Warp.txt).
- `fonts/HerdrPromptMono-Bold.ttf`: versão modificada e renomeada da JetBrainsMono Nerd Font Bold ([JetBrains Mono](https://github.com/JetBrains/JetBrainsMono) com os ícones do [Nerd Fonts](https://github.com/ryanoasis/nerd-fonts)), acrescida dos ícones da `PromptIcons` por `dotfiles/prompt-icons/merge.py`. SIL OFL 1.1. [Aviso](fonts/LICENSE-HerdrPromptMono.txt).
- A JetBrainsMono Nerd Font original não é distribuída aqui (`setup.sh` baixa da release oficial do Nerd Fonts).
- `dotfiles/prompt-icons/svg/` e `dotfiles/fonts/PromptIcons.ttf`: ícones Resend, Neon e Clerk do [Simple Icons](https://github.com/simple-icons/simple-icons), CC0 1.0, convertidos em fonte por `dotfiles/prompt-icons/build.py`.
- Gruvbox: esquema de cores de [morhetz](https://github.com/morhetz/gruvbox), seguindo a aparência Gruvbox Dark utilizada como referência.
- `integrations/antigravity/` e `runtime/resume.py`: helpers originais desta personalização; não incluem código dos CLIs.

Nomes e marcas identificam suas origens. Projeto independente, sem endosso dos projetos citados.
