> ⚠️ **AVISO / NOTICE**
> 🇧🇷 **Este projeto foi desenvolvido com o auxílio de Inteligência Artificial (Claude, da Anthropic).** Pode conter erros: revise o código e use por sua conta e risco.
> 🇺🇸 **This project was developed with the help of Artificial Intelligence (Claude, by Anthropic).** It may contain mistakes: review the code and use it at your own risk.

<p align="center">
  <img src="assets/logo.png" width="110" alt="OptiLock logo">
</p>

<h1 align="center">OptiLock</h1>

<p align="center">
  <b>Mantenha o <code>gameinfo.gi</code> do Deadlock numa config de otimização, sem perder os seus ajustes.</b><br>
  <b>Keep Deadlock's <code>gameinfo.gi</code> on an optimization config without losing your own tweaks.</b>
</p>

<p align="center">
  <img src="docs/screenshot-pt.png" width="48%" alt="OptiLock (PT)">
  <img src="docs/screenshot-en.png" width="48%" alt="OptiLock (EN)">
</p>

<sub>Os prints usam o modo `--demo` com arquivos **inventados**. / Screenshots use `--demo` mode with **made-up** files.</sub>

[🇧🇷 Português](#-português) · [🇺🇸 English](#-english) · [Créditos / Credits](#-créditos--credits)

---

# 🇧🇷 Português

## O que é

A comunidade do Deadlock mantém arquivos `gameinfo.gi` otimizados (mais FPS, menos efeitos) no repositório [Sqooky/OptimizationLock](https://github.com/Sqooky/OptimizationLock). O problema: **a cada atualização do jogo o arquivo é sobrescrito** e você precisa refazer seus ajustes na mão.

O **OptiLock** resolve isso: baixa a config escolhida, **reaplica os seus overrides** (valores fixos e linhas comentadas), confere se o arquivo ficou íntegro, faz **backup** e grava. Se algo der errado, **restaura** com um clique.

> Não é um programa oficial da Valve nem do projeto OptimizationLock. Ele só edita o arquivo `gameinfo.gi` da sua instalação. Mexer nesse arquivo é por sua conta e risco.

### Recursos

- **Reaplica sozinho:** opção para vigiar o `gameinfo.gi` e reaplicar a config quando o jogo resetar o arquivo (espera o Deadlock fechar). Pode iniciar com o Windows.
- **Mantém seus mods:** preserva os caminhos extras do `SearchPaths`.
- **Várias configs prontas:** Sqooky (recomendada), Sqooky Max FPS, Boot, Kaizuchaneru (specs mínimas), Piggy, Eskay e Clean. Ou cole o link de qualquer `gameinfo.gi` do GitHub.
- **Ajustes prontos:** FOV (digite de 80 a 120), limite de FPS, FPS do menu, bloom e SSAO em listas, sem digitar.
- **Editor de overrides dentro do programa:** `fps_max 144` fixa um valor; `// r_farz` força a linha comentada. Fica salvo em `%APPDATA%\OptiLock\overrides.gi`.
- **Simulação (dry-run)** e **diferenças linha a linha** antes de gravar, mais um resumo do que mudou na config nova.
- **Backup automático** ao lado do `gameinfo.gi`, lista de backups e **restauração** do que você escolher.
- **Detecta o Deadlock sozinho**, inclusive em outro HD (lê as bibliotecas da Steam).
- **Seguro:** confere as chaves `{ }` antes de gravar, grava de forma atômica, recusa links que não sejam do GitHub e avisa se o jogo estiver com o arquivo travado.
- Português e inglês.

## Instalação

### Opção 1: programa pronto (`.exe`)

1. Abra a aba **Releases** e baixe o `OptiLock.exe`.
2. Dê dois cliques. Não precisa instalar nada.

> O Windows SmartScreen pode avisar que o programa é "desconhecido", porque o `.exe` não é assinado. Clique em **Mais informações → Executar assim mesmo**, ou use a opção 2 e confira o código.

### Opção 2: pelo código (Python)

1. Instale o [Python 3.10+](https://www.python.org/downloads/) (marque **Add to PATH**).
2. Baixe o código (**Code → Download ZIP**), extraia e rode na pasta: `pip install -r requirements.txt`
3. Dê dois cliques em `optilock.pyw`.

Para gerar o seu `.exe`: dois cliques em `build_exe.bat` (sai em `dist\OptiLock.exe`).

## Como usar

1. **Feche o Deadlock** (e deixe a Steam aberta ou fechada, tanto faz).
2. Aba **Overrides:** escreva seus ajustes e clique em **Salvar overrides**. Exemplo:
   ```
   # valores fixos
   fps_max 144
   r_aspectratio 2.4
   # forçar comentado
   // r_farz
   ```
3. Aba **Atualizar:** escolha a config, confira o caminho do `gameinfo.gi` (**Detectar** acha sozinho) e clique em **Atualizar agora**.
4. Depois de cada atualização do Deadlock, repita o passo 3.
5. Algo deu errado? Aba **Backups → Restaurar o selecionado**.

Dica: marque **Só simular** para ver o que seria feito sem gravar nada.

Opções de linha de comando: `--lang pt|en` e `--demo` (arquivos de exemplo, nada real é alterado).

## Limitações

- As configs vêm de repositórios de terceiros. Se o autor renomear ou apagar uma pasta, o OptiLock avisa que o link falhou; use "Outro link do GitHub".
- A Steam ou uma atualização do jogo pode restaurar o `gameinfo.gi` original. É para isso que o OptiLock existe: rode de novo.
- Alterar o `gameinfo.gi` pode ser visto como modificação de arquivos do jogo. Confira as regras do jogo e use por sua conta e risco.

## Para quem quer mexer no código

```
python -m unittest discover -s tests -t .   # testes offline da lógica
python optilock.pyw --demo                   # interface com arquivos de exemplo
```

A lógica fica em `optilock/core.py` (sem interface, só biblioteca padrão) e a janela em `optilock/gui.py`.

---

# 🇺🇸 English

## What it is

The Deadlock community maintains optimized `gameinfo.gi` files (more FPS, fewer effects) in [Sqooky/OptimizationLock](https://github.com/Sqooky/OptimizationLock). The catch: **every game update overwrites the file** and you have to redo your tweaks by hand.

**OptiLock** fixes that: it downloads the config you picked, **re-applies your overrides** (locked values and commented-out lines), checks the file is intact, makes a **backup** and writes it. If anything goes wrong, **restore** with one click.

> Not an official Valve or OptimizationLock program. It only edits the `gameinfo.gi` of your install. Editing that file is at your own risk.

### Features

- **Re-applies by itself:** option to watch `gameinfo.gi` and re-apply the config when the game resets it (waits for Deadlock to close). Can start with Windows.
- **Keeps your mods:** preserves the extra `SearchPaths` entries.
- **Several ready configs:** Sqooky (recommended), Sqooky Max FPS, Boot, Kaizuchaneru (minimum spec), Piggy, Eskay and Clean. Or paste the link to any `gameinfo.gi` on GitHub.
- **Ready-made settings:** FOV (type 80 to 120), FPS limit, menu FPS, bloom and SSAO as drop-downs, no typing.
- **Overrides editor inside the app:** `fps_max 144` locks a value; `// r_farz` forces the line commented out. Saved in `%APPDATA%\OptiLock\overrides.gi`.
- **Dry run** and **line-by-line differences** before writing, plus a summary of what changed in the new config.
- **Automatic backup** next to `gameinfo.gi`, a backup list and **restore** of the one you pick.
- **Finds Deadlock by itself**, even on another drive (reads the Steam libraries).
- **Safe:** checks the `{ }` braces before writing, writes atomically, refuses non-GitHub links and tells you if the game has the file locked.
- Portuguese and English.

## Installation

### Option 1: ready-made program (`.exe`)

1. Open the **Releases** tab and download `OptiLock.exe`.
2. Double-click it. Nothing to install.

> Windows SmartScreen may warn that the program is "unknown" because the `.exe` is not signed. Click **More info → Run anyway**, or use option 2 and review the code.

### Option 2: from source (Python)

1. Install [Python 3.10+](https://www.python.org/downloads/) (tick **Add to PATH**).
2. Download the code (**Code → Download ZIP**), extract it and run in the folder: `pip install -r requirements.txt`
3. Double-click `optilock.pyw`.

To build your own `.exe`: double-click `build_exe.bat` (output: `dist\OptiLock.exe`).

## How to use

1. **Close Deadlock** (Steam can stay open or closed).
2. **Overrides** tab: write your tweaks and click **Save overrides**. Example:
   ```
   # locked values
   fps_max 144
   r_aspectratio 2.4
   # force commented out
   // r_farz
   ```
3. **Update** tab: pick the config, check the `gameinfo.gi` path (**Detect** finds it) and click **Update now**.
4. After every Deadlock update, repeat step 3.
5. Something went wrong? **Backups → Restore selected**.

Tip: tick **Dry run only** to see what would happen without writing anything.

Command-line options: `--lang pt|en` and `--demo` (sample files, nothing real is touched).

## Limitations

- Configs come from third-party repositories. If an author renames or deletes a folder, OptiLock tells you the link failed; use "Other GitHub link".
- Steam or a game update may restore the original `gameinfo.gi`. That is what OptiLock is for: run it again.
- Changing `gameinfo.gi` may count as modifying game files. Check the game's rules and use it at your own risk.

## For developers

```
python -m unittest discover -s tests -t .   # offline logic tests
python optilock.pyw --demo                   # interface with sample files
```

The logic lives in `optilock/core.py` (no UI, standard library only) and the window in `optilock/gui.py`.

---

# 🤝 Créditos / Credits

- 🇧🇷 **Configs de otimização:** [Sqooky/OptimizationLock](https://github.com/Sqooky/OptimizationLock) e os autores de cada config (Sqooky, Boot, Kaizuchaneru, Piggy, Eskay). O OptiLock **não inclui** nenhum desses arquivos: ele baixa direto do repositório deles.
- 🇧🇷 **Projeto original:** o OptiLock é derivado do *gameinfo-updater*, o auto updater do [Sqooky/OptimizationLock](https://github.com/Sqooky/OptimizationLock/tree/main/auto%20updater), feito por **Neb** e atualizado por **Bonclide** (licença GPL-3.0). A lógica de overrides e o formato do arquivo vêm dele; aqui ganhou interface gráfica e outros recursos.
- 🇺🇸 **Optimization configs:** [Sqooky/OptimizationLock](https://github.com/Sqooky/OptimizationLock) and each config's authors (Sqooky, Boot, Kaizuchaneru, Piggy, Eskay). OptiLock **does not ship** any of those files: it downloads them straight from their repository.
- 🇺🇸 **Original project:** OptiLock is derived from *gameinfo-updater*, the auto updater in [Sqooky/OptimizationLock](https://github.com/Sqooky/OptimizationLock/tree/main/auto%20updater), made by **Neb** and updated by **Bonclide** (GPL-3.0 license). The overrides logic and file format come from it; this version adds a graphical interface and other features.

<sub>Deadlock® is a trademark of Valve Corporation. This project is unofficial. / Deadlock® é marca da Valve Corporation. Projeto não oficial.</sub>

## Licença / License

[GPL-3.0](LICENSE)
