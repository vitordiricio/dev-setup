# 1. Autocomplete inline em cinza (disponível globalmente)
ble-face -s auto_complete "fg=242,bg=none"

# 2. Hook de sintaxe: executado assim que a engine de highlighting do ble.sh inicializa
function ble/highlight-custom-setup {
  # Comandos válidos em verde (builtin como cd, aliases, funções e binários)
  ble-face -s command_builtin "fg=green,bg=none"
  ble-face -s command_alias "fg=green,bg=none"
  ble-face -s command_function "fg=green,bg=none"
  ble-face -s syntax_command "fg=green,bg=none"
  ble-face -s syntax_error "fg=red,bg=none"

  # Remove o azul e o sublinhado de diretórios e caminhos de arquivo
  ble-face -s filename_directory "none"
  ble-face -s filename_link "none"
  ble-face -s filename_orphan "none"
  ble-face -s filename_executable "none"
  ble-face -s filename_other "none"

  # Cores de argumentos e delimitadores limpas (texto padrão Gruvbox)
  ble-face -s syntax_default "none"
  ble-face -s syntax_delimiter "none"
}

# Registra a função para rodar na inicialização da sintaxe
blehook/eval-after-load syntax ble/highlight-custom-setup
