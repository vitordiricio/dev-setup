# herdr-warp

Uma experiência visual inspirada no **Warp com Gruvbox**, construída como uma camada de personalização do [Noctua](https://github.com/othavi0/noctua-layout) para o [Herdr](https://github.com/herdrdev/herdr-app).

![Ilustração do layout Warp Gruvbox](layouts/warp-gruvbox.svg)

O projeto mantém o modelo do Herdr: **spaces na sidebar, abas no topo e splits dentro das abas**. Agents, Idle, menus, botões, Files e Changes continuam disponíveis. O resultado aproxima o visual do Warp, sem substituir o terminal ou alterar seu código-fonte.

## O que muda

- Paleta Gruvbox Dark, destaque laranja, hover e seleção com cores inspiradas no Warp.
- Roboto na interface, títulos de 12 px e subtítulos de 10 px, com altura de linha 1.2.
- Sidebar de 248 px, ícones circulares de 24 px e ajustes de espaçamento e alinhamento.
- Nome do space na primeira linha; título da aba ativa na segunda.
- Toggle **Detailed view** à esquerda do botão de recolher a sidebar: spaces em acordeões, abas agrupadas e splits em linhas verticais com seus ícones.
- Conectores arredondados, recuo reduzido e marcadores verticais de tamanho fixo: discretos nas abas inativas e laranja na selecionada, sem contorno retangular.
- Nomes de sessão nas linhas detalhadas e em Agents/Idle. Em Agents, o título é o space; o subtítulo só aparece quando há nome de sessão, sem numeração automática.
- Toggle ao lado de **Machines** para mostrar ou ocultar Agents e Idle juntos e liberar altura para os spaces.
- Terminais ociosos mostram o shell, como `bash` ou `zsh`, em vez de endereços como `t1`. Programas ativos e nomes manuais continuam respeitados.
- Terminal com JetBrainsMono Nerd Font, tamanho-base 13, padding `[14, 12]` e opacidade interna de 84%.
- Barra inferior de pasta/branch da área do terminal oculta.
- Opção de usar **Ctrl+V para colar**, preservando os demais atalhos.
- Mensagens automáticas do core desativadas com `notes = false`, preservando as outras configurações.
- Files, Changes, cabeçalho dos painéis e status usam os componentes nativos do Herdr e acompanham suas atualizações.
- Nomes manuais de painéis respeitados; abas criadas pelo menu de agentes acompanham o nome da conversa.
- Rolagem suave das abas com limiar e intervalo entre trocas; a barra acompanha a aba selecionada.
- Pins de agentes usam a pinagem nativa, com migração das preferências locais anteriores.

## Requisitos

- Herdr App **0.1.18 ou posterior** — validado com **App 0.1.18 e Core 0.1.22 no Linux**. O instalador verifica a versão do app.
- Python **3.11 ou posterior**; o instalador usa somente a biblioteca padrão, incluindo `tomllib` para validar a configuração do core.
- `git` para clonar este projeto e para as funções de repositórios do Noctua.
- **JetBrainsMono Nerd Font instalada no sistema**. Ela não está incluída; Roboto está incluída com sua licença.
- Acesso à internet para obter a revisão fixada do Noctua. Uma cópia local também pode ser usada.

## Instalar

```sh
git clone https://github.com/vitordiricio/herdr-warp.git
cd herdr-warp

# Conferir o que será instalado, sem alterar o destino:
./scripts/install.sh --dry-run

# Instalar e ativar no Herdr aberto:
./scripts/install.sh --activate
```

Para instalar também o ajuste de Ctrl+V:

```sh
./scripts/install.sh --ctrl-v --activate
```

Por padrão, o destino é `${HERDR_APP_HOME:-~/.config/herdr-app}`. Também é possível usar `--home /caminho/para/herdr-app`. O instalador prepara tudo numa pasta temporária antes de escrever e cria um backup dos arquivos substituídos em `backups/herdr-warp-<data>/`, com um manifesto dos arquivos anteriores e novos.

Ele instala `layouts/warp-gruvbox.*`, `themes/warp-gruvbox.json`, quatro mods (`warp-chrome`, `warp-spaces`, `warp-agents` e `warp-tabs`), as fontes Roboto e os avisos de licença. Não altera os componentes nativos nem os mods originais Noctua. O ajuste opcional de Ctrl+V mescla somente essa tecla na seção `terminal` de `keys.json`.

Em instalações anteriores, as pastas `warp-files`, `warp-changes`, `warp-pane` e `warp-status` ficam no disco para permitir reversão, mas o layout deixa de usá-las. O instalador não apaga mods ou preferências do usuário.

Toda instalação também define `notes = false` em `${XDG_CONFIG_HOME:-~/.config}/herdr-core/config.toml`, mesmo se a opção estiver `true`. Se o arquivo ou a opção não existir, cria o necessário. Preserva as demais opções, comentários e permissões existentes; um arquivo que já tenha `notes = false` fica inalterado. TOML inválido interrompe a instalação antes de escrever nos destinos.

Isso desativa avisos automáticos enviados aos agentes e as marcações `<hc …>` em mensagens. O envio explícito por `hc send`, a detecção de status e as notificações visuais continuam disponíveis. O instalador não reinicia o core nem os agentes.

Para instalar em diretórios de teste ou usar outro core, informe **ambos os destinos**: `--home /caminho/herdr-app --core-home /caminho/herdr-core`. `--home` sozinho altera apenas o destino da interface; o caminho padrão do core continua sendo o descrito acima. `--dry-run` informa o ajuste do core sem criar ou modificar nenhum dos destinos.

Se instalar sem `--activate`, ative depois:

```sh
herdr-app do layout.switch --name warp-gruvbox
```

O zoom pessoal é preservado. As medidas acima são as medidas-base, em 100%. Para voltar a essa escala, use `Ctrl+0` no Herdr ou:

```sh
herdr-app do app.zoom_reset
```

## Como o pacote funciona

Não é um fork do binário do Herdr. O instalador obtém a revisão do Noctua registrada em [`upstream.json`](upstream.json), confere os hashes dos arquivos necessários, cria cópias `warp-*` e aplica as transformações de [`scripts/style.py`](scripts/style.py). A revisão está fixada para que mudanças futuras do Noctua não alterem o resultado silenciosamente.

O Noctua não declara uma licença geral nessa revisão. Seus mods completos não são incluídos neste repositório: o original é obtido diretamente do projeto durante a instalação. **Esse download separado não concede permissões adicionais nem resolve a ausência de licença para os acréscimos específicos do Noctua.** Essa pendência permanece; os trechos herdados do Herdr e os recursos de terceiros mantêm suas respectivas licenças. Veja [THIRD_PARTY.md](THIRD_PARTY.md).

As mudanças posteriores à base visual estão em [`customizations/mods.json`](customizations/mods.json), como transformações por linhas com hashes de entrada e saída, e em `customizations/mods/`, com os helpers e ícones próprios. As regras de nomes, leitura segura de preferências, rolagem e apresentação de agentes estão em [`customizations/lib/presentation.js`](customizations/lib/presentation.js). Há uma única fonte no repositório; o instalador inclui uma cópia em cada mod para respeitar o isolamento de imports do Herdr. Ele valida os hashes e gera os quatro mods completos somente no destino de instalação.

## Atualizações do Herdr

| Camada | Responsabilidade | Como recebe atualizações |
| --- | --- | --- |
| Tema e layout | Cores, fontes, opacidade, dimensões e composição | Arquivos declarativos próprios, sem substituir o motor do app |
| `files`, `changes`, `pane`, `workspace-status` | Navegação de arquivos, previews, diff/commit, cabeçalhos e status | Diretamente do Herdr instalado; o pacote não copia seu código |
| Menus, configurações, picker, worktrees, notificações e terminal | Ações, processos e integrações nativas | Diretamente do Herdr instalado |
| Quatro mods `warp-*` | Visual das abas e da sidebar, acordeões, agrupamento de splits, nomes, toggles e apresentação de agentes | Código próprio da personalização, dependente das APIs públicas |

Os componentes nativos acompanham as próximas versões sem reinstalar a personalização. Em Files, Changes e no cabeçalho dos painéis alguns detalhes de borda e tamanho são os do componente nativo, mantendo nosso tema e a composição do layout.

Os quatro mods próprios ainda precisam ser revisados se o Herdr mudar suas APIs ou regras relevantes. Não há promessa de compatibilidade automática com toda versão futura; a mudança elimina as cópias dos componentes de arquivos/diff e reduz o trabalho de integração. Não há serviço atualizando patches em segundo plano, nem edição dos arquivos nativos a cada início do app.

Nesta atualização, foram incorporadas as correções de rolagem/visibilidade de abas, títulos de sessões, nomes de painéis, estados de agentes e proteção contra preferências inválidas. A sidebar consulta refs/diffs Git, sem fazer um `git status` completo; suspende novas consultas com a janela inativa, limita a concorrência e cancela observadores de repositórios que deixaram de ser usados. Files/Changes fazem suas consultas pela implementação nativa atual.

Para instalar usando uma cópia local da revisão esperada:

```sh
git clone https://github.com/othavi0/noctua-layout.git /tmp/noctua-layout
git -C /tmp/noctua-layout checkout f42f701e85c3e99b04eca721a240144f8f67c9ef
./scripts/install.sh --noctua-source /tmp/noctua-layout --activate
```

## O que fica fora

Sessões, terminais em execução, nomes dos seus spaces, histórico, diretórios de projetos, credenciais, estado de painéis e configurações pessoais não fazem parte do pacote. `settings.json`, `view.json`, `shared.json` e `data/` não são publicados nem copiados do computador de origem.

A sidebar mantém consultas Git para branches, worktrees e contagens de mudanças. Leitura de arquivos, previews e ações de commit em Changes ficam nos componentes nativos do Herdr; commits continuam exigindo uma ação do usuário. O download das dependências acontece no instalador; esta personalização não adiciona chamadas de rede aos mods.

## Controles e nomes de sessão

O botão ao lado de recolher a sidebar alterna a visão compacta/detalhada. Na visão detalhada, o chevron do space recolhe suas abas. Cada ramo corresponde a uma aba real; seus painéis aparecem um abaixo do outro. Clicar num painel seleciona seu space e sua aba e revela a composição completa, desfazendo um eventual zoom de painel. Menus, splits e ações continuam disponíveis.

O botão de agente, à direita de Machines no rodapé, mostra/oculta Agents e Idle juntos. O Herdr persiste essa visibilidade com suas APIs nativas. O modo detalhado e os acordeões usam as chaves `warp.sidebar.detailed` e `warp.sidebar.details-closed`; os valores pessoais dessas preferências não são distribuídos.

Nomes manuais de abas têm prioridade. Uma aba com o nome exato do programa (como o + cria “Claude Code”) acompanha o título da conversa, seguindo a regra nativa. Nomes manuais de painéis aparecem nas linhas detalhadas e no cabeçalho nativo. As sessões sem nome usam o nome do programa nas abas e apenas o space em Agents. Para o nome interno de um CLI aparecer, ele precisa publicá-lo como título do terminal. Há instruções para Codex e um instalador opcional para Antigravity em [integrations/README.md](integrations/README.md). A instalação principal não modifica configurações dos CLIs.

Pins de agentes usam `terminal.pin`, acompanhando o core e outros clientes. Ao abrir Agents, os pins locais da versão anterior são migrados quando seus terminais aparecem; uma máquina offline não perde seus pins pendentes. O acordeão Idle e os pins de spaces continuam preferências da apresentação.

As notificações nativas do Herdr mantêm o comportamento original.

## Limites e reversão

A opacidade de 84% configurada aqui é **interna**. O pacote não ativa transparência da janela nem blur. O Herdr atual oferece `window_blur` e cores com alpha quando o sistema suporta, mas isso é uma configuração separada. Renderização de fontes, detecção de programas e outras funções continuam dependendo do Herdr e do sistema. Não é uma cópia idêntica do Warp e não tem afiliação com os projetos citados.

Para deixar de usar o layout, escolha outro no Herdr, pressione `Ctrl+Shift+L` ou execute:

```sh
herdr-app do layout.switch --name main
```

Para desfazer substituições de arquivos, restaure os caminhos listados em `previous` no `manifest.json` do backup correspondente. A lista `new` identifica os arquivos que antes não existiam. Se usou `--ctrl-v`, a versão anterior de `keys.json`, quando existente, está nesse mesmo backup. Não restaure arquivos de outros backups sem conferir suas alterações posteriores.

Quando a configuração do core muda, o manifesto também registra `core.path` (destino absoluto) e `core.previous`. Se `core.previous` for `core/config.toml`, esse arquivo do backup contém a configuração anterior e pode ser restaurado em `core.path`. Se for `null`, o arquivo não existia antes; confira alterações posteriores antes de removê-lo. Se `notes` já estava `false`, não há entrada `core`, pois o arquivo não foi alterado. Trocar somente o layout não reativa as mensagens automáticas.

## Desenvolvimento

```sh
python3 -m unittest discover -s tests -v
# Opcional, com Node.js para validar os helpers puros de navegação e nomes:
node --test tests/sidebar.test.mjs
```

Depois de instalar num destino de teste, valide os quatro mods com `herdr-app check <destino>/mods/warp-<nome>`. A geração e os quatro mods foram validados no Herdr 0.1.18; os modos compacto/detalhado, os splits, nomes de painéis e os componentes nativos Files/Changes foram conferidos na janela. Os testes verificam atalhos, backup, dry run, hashes, referências aos componentes nativos, alteração isolada de `notes` e as regras de apresentação/navegação.

Contribuições originais à camada de personalização estão sob MIT. Os dois SVGs provenientes de `app/assets` do Warp estão sob AGPLv3, e Roboto sob OFL 1.1; esses recursos não são relicenciados pela MIT deste projeto. A ausência de licença geral do Noctua permanece documentada.
