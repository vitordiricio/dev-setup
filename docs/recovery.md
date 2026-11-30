# Recuperação de conversas

Ative com `./scripts/install.sh --resume --activate`. Implementação local para Linux e terminais **Bash interativos raiz do Herdr**, validada com Core 0.1.22. Não dá suporte automático a máquinas remotas, outros shells ou sessões abertas diretamente como programa raiz sem Bash.

## Comportamento

1. Hooks silenciosos de `SessionStart` e `Stop` registram o identificador real da conversa, programa, diretório e identidade do terminal/core. Subagentes e callbacks que não pertencem ao processo do terminal são recusados.
2. O core continua preservando seus spaces, abas e splits. Depois de um novo boot, recria cada terminal mantido como um shell, com seu endereço original.
3. Um bloco gerenciado no final de `.bashrc` reconhece somente o Bash raiz desse terminal. Se houver conversa ativa registrada no boot anterior, retoma diretamente no seu TTY:

   ```text
   claude --resume IDENTIFICADOR
   codex --no-daemon resume IDENTIFICADOR
   agy --conversation IDENTIFICADOR
   ```

O CLI recebe seu próprio grupo de processos em primeiro plano, como quando iniciado pelo shell. Isso permite ao core identificar o agente, manter seus indicadores nativos e devolver o TTY ao Bash quando ele sair. A integração restaura o foreground e os modos do terminal no encerramento.

4. Ao encerrar o CLI e retornar ao prompt, a conversa deixa de ser candidata à retomada. Fechar somente a janela do Herdr mantém o core e seus processos como antes. A retomada não relança agentes ao simplesmente abrir/fechar a GUI no mesmo boot.

Cada conversa tem no máximo uma tentativa automática por boot, inclusive se o comando falhar. Não há `hc send`, `eval`, mensagens ao modelo ou comando digitado sobre um agente já aberto. A retomada usa o histórico próprio do CLI; **não recupera o processo original, tarefas em execução ou flags temporárias de lançamento**. Não ativa `--dangerously-*`, muda permissões ou envia uma mensagem de continuação. Pode exigir login/entrada do usuário conforme o próprio CLI.

O helper consulta o socket local existente, com dono igual ao usuário, sem iniciar/reiniciar o core. Caminhos, namespace do core, criação do terminal e diretório precisam corresponder; casos ambíguos ficam sem retomada automática.

## Arquivos e alterações

- Helper instalado: `~/.config/herdr-app/integrations/resume.py`.
- Configuração e metadados: `data/warp-resume/config.json` e `sessions.json`, dentro do home do Herdr. Diretório 0700 e metadados 0600. Não são publicados.
- `.bashrc`: bloco delimitado, preservando o restante. Usa `blehook PRECMD` quando disponível, senão mescla `PROMPT_COMMAND`. Só age em novos shells raiz do Herdr.
- Dentro desses shells, `codex()` acrescenta `--no-daemon`, conforme o manual do core. Isso mantém o processo e seus comandos vinculados ao terminal correto. Não substitui uma função/alias do usuário já existente. Uma função própria que use daemon pode impedir captura confiável; não há adivinhação por diretório ou arquivo mais recente.
- Claude: mescla dois hooks em `~/.claude/settings.json`, preservando outros hooks e opções.
- Codex: mescla dois hooks em `~/.codex/hooks.json`. A API oficial `codex app-server` calcula e grava confiança **somente nas duas definições exatas instaladas** em `config.toml`. Não chama modelos nem libera hooks de terceiros. Se Codex estiver ausente, a confiança fica pendente para uma nova execução do instalador após instalá-lo.
- AGY: entrada nomeada `herdr-warp-resume` em `~/.gemini/config/hooks.json`. Retorna `{}` sem contexto adicional; não altera permissões, configuração de modelo ou o provedor de títulos existente.

Os CLIs já abertos não precisam ser encerrados. Seus próximos eventos capturam a identidade; AGY também pode ser identificado pelo lock de presença com PID exato no Linux. Sessões antigas sem evento/identidade confiável não são adivinhadas. Ativação do bloco Bash acontece somente em novos shells, incluindo aqueles recriados pelo core depois do próximo boot.

O ícone de seta circular na barra superior abre o estado local da retomada. Também há o comando `herdr-app do warp-restore.open`. A captura de status pela GUI funciona com sidebar/Agents ocultos.

## Desativar ou reverter

Para impedir futuras capturas e retomadas, altere **somente o arquivo próprio da integração** `data/warp-resume/config.json` para:

```json
{"enabled": false}
```

Terminais já abertos não são encerrados. A função Codex instalada num shell atual continua até esse shell terminar; em novos shells o bloco não será ativado. Para remover a integração, retire o bloco delimitado de `.bashrc`, os handlers cujo comando aponta para `integrations/resume.py` de Claude/Codex e a entrada `herdr-warp-resume` do AGY. Preserve outros hooks e suas configurações.

Há cópias anteriores no backup `backups/herdr-warp-<data>/resume/manifest.json`. Ele lista destinos absolutos e a cópia anterior (ou `null`, se novo). Confira mudanças posteriores antes de restaurar um arquivo inteiro, especialmente `config.toml` e `.bashrc`. Trocar o layout sozinho não desativa a integração.

## Verificação e limites

A suíte cobre retorno ao prompt, boot igual, boot novo, identidade divergente, diretório divergente, duplicação, desligamento, metadados inválidos e hooks silenciosos. O teste de integração cria um **core exclusivo temporário**, captura um hook de CLI falso e verifica sua retomada num TTY real após recuperação do terminal, com boot simulado. Não acessa contas de agentes nem executa modelos.

Não foi feito desligamento físico do computador durante a implementação. O próximo reboot real valida também a ordem de inicialização e o encerramento específicos da máquina. Sessões cujo histórico foi apagado, agentes desinstalados ou arquivos movidos podem exigir retomada manual. O histórico dos CLIs continua sendo responsabilidade dos próprios CLIs.

Referências dos protocolos: [Herdr core](https://github.com/herdrdev/herdr-core), [Claude hooks](https://code.claude.com/docs/en/hooks), [Codex hooks](https://learn.chatgpt.com/docs/hooks.md), [AGY hooks](https://antigravity.google/docs/hooks.md).

## Sessões recuperadas pela versão anterior

A versão inicial retomava o CLI no grupo de processos do Bash durante `.bashrc`. A conversa funcionava, mas o core podia limpar seus indicadores e apresentar `bash`. A correção de lançamento vale para novas retomadas.

Para sessões antigas ainda abertas, a sidebar e a barra de abas têm compatibilidade temporária: confirmam a cadeia exata Bash → helper de recuperação → CLI, os argumentos de retomada e o identificador registrado, lendo somente metadados de processos Linux. Usam o nome/ícone do catálogo nativo de programas. A identidade visual expira se a verificação parar; não basta um título ou um registro antigo. Não inventam estados de trabalho nem alteram os processos. Essa compatibilidade deixa de ser usada quando o CLI termina ou a detecção nativa já identifica outro programa.
