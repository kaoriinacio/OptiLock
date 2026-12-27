"""Texts in Portuguese (pt) and English (en). / Textos em português (pt) e inglês (en)."""
from __future__ import annotations

import locale
import os

STR = {
    "pt": {
        # errors
        "err.network": "Sem conexão com o GitHub: {detail}",
        "err.http": "O GitHub respondeu com erro HTTP {detail}. A config pode ter sido renomeada ou removida.",
        "err.bad_url": "Só aceito links do GitHub (github.com ou raw.githubusercontent.com).",
        "err.not_gameinfo": "O arquivo baixado não parece um gameinfo.gi (sem bloco ConVars). Nada foi gravado.",
        "err.braces": "As chaves {{ }} do arquivo final ficaram desbalanceadas ({detail}). Nada foi gravado.",
        "err.no_convars": "Não achei o bloco ConVars no arquivo.",
        "err.locked": "Sem permissão para gravar em {detail}. Feche o Deadlock (e a Steam, se precisar) e tente de novo.",
        "err.no_gameinfo": "Escolha o arquivo gameinfo.gi (botão Procurar ou Detectar).",
        "err.gameinfo_missing": "Arquivo não encontrado: {detail}",
        "err.no_backup": "Nenhum backup encontrado em {detail}.",
        "err.unknown_config": "Config desconhecida: {detail}",
        "err.generic": "Erro: {detail}",
        "err.game_running": "O Deadlock está aberto. Feche o jogo e tente de novo.",
        "r.paths": "Caminhos de mods preservados",
        "opt.auto": "Reaplicar sozinho quando o jogo resetar o arquivo (fica perto do relógio)",
        "opt.boot": "Iniciar com o Windows",
        "auto.on": "Vigiando o gameinfo.gi. Se ele não estiver com a sua config (ou for resetado), reaplico a config escolhida e os overrides salvos.",
        "auto.applied": "gameinfo.gi resetado: config reaplicada.",
        "auto.wait_game": "gameinfo.gi resetado, mas o Deadlock está aberto. Reaplico quando você fechar.",
        "auto.off_restore": "Reaplicação automática desligada para não desfazer a restauração.",
        "tray.open": "Abrir", "tray.quit": "Sair",
        # report
        "r.source": "Origem", "r.target": "Alvo",
        "r.upstream": "Mudanças na config nova (sem contar seus overrides)",
        "r.up_added": "ADICIONADO", "r.up_removed": "REMOVIDO", "r.up_changed": "ALTERADO", "r.up_toggled": "ATIVADO/DESATIVADO",
        "r.up_none": "Nenhuma mudança de convar na config nova.",
        "r.overrides": "Seus overrides",
        "r.set": "VALOR FIXADO", "r.injected": "INSERIDO (não existe na config)", "r.commented": "COMENTADO",
        "r.already": "JÁ ESTAVA COMENTADO", "r.not_found": "NÃO ENCONTRADO na config (sem efeito)",
        "r.ov_none": "Nenhum override aplicado.",
        "r.dry": "SIMULAÇÃO: nada foi gravado.",
        "r.written": "Gravado: {path}", "r.backup": "Backup: {path}", "r.no_backup": "Sem backup (desligado ou arquivo novo).",
        "r.warn_both": "'{name}' está fixado e comentado ao mesmo tempo; vale o valor fixado.",
        "r.warn_line": "Linha {n} dos overrides não entendida: {text}",
        "r.diff": "Diferenças (arquivo atual → novo)", "r.nodiff": "(sem diferenças)",
        "r.restored": "Restaurado: {src} → {dst}",
        # app
        "app.sub": "Mantém o gameinfo.gi do Deadlock numa config de otimização, reaplicando os seus ajustes",
        "tab.update": "Atualizar", "tab.overrides": "Overrides", "tab.backups": "Backups",
        "src": "Config", "src.custom": "Outro link do GitHub…", "src.url": "Link (github.com ou raw.githubusercontent.com)",
        "gi": "Arquivo gameinfo.gi", "browse": "Procurar", "detect": "Detectar",
        "detected": "Encontrado: {path}", "not_detected": "Não achei a pasta do Deadlock. Use Procurar.",
        "opt.dry": "Só simular (não grava nada)", "opt.diff": "Mostrar diferenças linha a linha", "opt.backup": "Fazer backup antes de gravar",
        "btn.update": "Atualizar agora", "btn.clear": "Limpar log",
        "confirm": "Vai substituir o gameinfo.gi. Um backup é feito antes. Continuar?",
        "yes": "Sim", "no": "Não",
        "ov.help": "Uma regra por linha. Linhas com # são comentários.\n  nome valor   → fixa o valor\n  // nome      → força comentado",
        "ov.save": "Salvar overrides", "ov.example": "Colocar exemplo", "ov.saved": "Overrides salvos em {path}",
        "ov.open": "Abrir pasta",
        "ov.apply": "Salvar e aplicar", "pre.fov": "FOV (80-120)", "pre.fps": "Limite de FPS", "pre.menu_fps": "FPS do menu",
        "pre.bloom": "Bloom", "pre.ssao": "Oclusão (SSAO)", "pre.config": "Da config", "pre.custom": "Personalizado",
        "pre.on": "Ligado", "pre.off": "Desligado", "pre.0": "Sem limite",
        "bk.title": "Backups ao lado do gameinfo.gi", "bk.none": "Nenhum backup ainda.",
        "bk.create": "Criar backup agora", "bk.restore": "Restaurar o selecionado", "bk.created": "Backup criado: {path}",
        "bk.pick": "Selecione um backup na lista.", "bk.confirm": "Restaurar {name}? O arquivo atual ganha um backup antes.",
        "busy": "Trabalhando…", "done": "Pronto.",
        "demo": "MODO DEMO · arquivos de exemplo",
        "cfg.sqooky": "Sqooky's OptimizationLock (recomendada)", "cfg.boot": "Boot's Maximum FPS",
        "cfg.kaiz": "Kaizuchaneru's Minimum Spec", "cfg.performance": "Sqooky's Max FPS (melhor desempenho)",
        "cfg.piggy": "Piggy's Config", "cfg.eskay": "Eskay's Config (variação da Sqooky)", "cfg.clean": "Limpa / quase vanilla",
        "example": "# Linhas com # são ignoradas.\n\n# Fixar valores:\nfps_max 144\nr_aspectratio 2.4\n\n# Forçar comentado:\n// r_farz\n",
    },
    "en": {
        "err.network": "No connection to GitHub: {detail}",
        "err.http": "GitHub answered with HTTP error {detail}. The config may have been renamed or removed.",
        "err.bad_url": "Only GitHub links are accepted (github.com or raw.githubusercontent.com).",
        "err.not_gameinfo": "The downloaded file does not look like a gameinfo.gi (no ConVars block). Nothing was written.",
        "err.braces": "The braces {{ }} of the final file are unbalanced ({detail}). Nothing was written.",
        "err.no_convars": "Could not find the ConVars block in the file.",
        "err.locked": "No permission to write to {detail}. Close Deadlock (and Steam if needed) and try again.",
        "err.no_gameinfo": "Pick the gameinfo.gi file (Browse or Detect button).",
        "err.gameinfo_missing": "File not found: {detail}",
        "err.no_backup": "No backups found in {detail}.",
        "err.unknown_config": "Unknown config: {detail}",
        "err.generic": "Error: {detail}",
        "err.game_running": "Deadlock is open. Close the game and try again.",
        "r.paths": "Mod paths kept",
        "opt.auto": "Re-apply by itself when the game resets the file (stays next to the clock)",
        "opt.boot": "Start with Windows",
        "auto.on": "Watching gameinfo.gi. If it does not have your config (or is reset), the chosen config and saved overrides are re-applied.",
        "auto.applied": "gameinfo.gi was reset: config re-applied.",
        "auto.wait_game": "gameinfo.gi was reset, but Deadlock is open. It will be re-applied when you close it.",
        "auto.off_restore": "Automatic re-apply turned off so it does not undo the restore.",
        "tray.open": "Open", "tray.quit": "Quit",
        "r.source": "Source", "r.target": "Target",
        "r.upstream": "Changes in the new config (not counting your overrides)",
        "r.up_added": "ADDED", "r.up_removed": "REMOVED", "r.up_changed": "CHANGED", "r.up_toggled": "TOGGLED",
        "r.up_none": "No convar changes in the new config.",
        "r.overrides": "Your overrides",
        "r.set": "VALUE LOCKED", "r.injected": "INSERTED (not in the config)", "r.commented": "COMMENTED OUT",
        "r.already": "ALREADY COMMENTED", "r.not_found": "NOT FOUND in the config (no effect)",
        "r.ov_none": "No overrides applied.",
        "r.dry": "DRY RUN: nothing was written.",
        "r.written": "Written: {path}", "r.backup": "Backup: {path}", "r.no_backup": "No backup (turned off or new file).",
        "r.warn_both": "'{name}' is both locked and commented; the locked value wins.",
        "r.warn_line": "Overrides line {n} not understood: {text}",
        "r.diff": "Differences (current file → new)", "r.nodiff": "(no differences)",
        "r.restored": "Restored: {src} → {dst}",
        "app.sub": "Keeps Deadlock's gameinfo.gi on an optimization config, re-applying your own settings",
        "tab.update": "Update", "tab.overrides": "Overrides", "tab.backups": "Backups",
        "src": "Config", "src.custom": "Other GitHub link…", "src.url": "Link (github.com or raw.githubusercontent.com)",
        "gi": "gameinfo.gi file", "browse": "Browse", "detect": "Detect",
        "detected": "Found: {path}", "not_detected": "Could not find the Deadlock folder. Use Browse.",
        "opt.dry": "Dry run only (writes nothing)", "opt.diff": "Show line-by-line differences", "opt.backup": "Back up before writing",
        "btn.update": "Update now", "btn.clear": "Clear log",
        "confirm": "This will replace gameinfo.gi. A backup is made first. Continue?",
        "yes": "Yes", "no": "No",
        "ov.help": "One rule per line. Lines starting with # are comments.\n  name value   → lock the value\n  // name      → force commented out",
        "ov.save": "Save overrides", "ov.example": "Insert example", "ov.saved": "Overrides saved to {path}",
        "ov.open": "Open folder",
        "ov.apply": "Save and apply", "pre.fov": "FOV (80-120)", "pre.fps": "FPS limit", "pre.menu_fps": "Menu FPS",
        "pre.bloom": "Bloom", "pre.ssao": "Occlusion (SSAO)", "pre.config": "From config", "pre.custom": "Custom",
        "pre.on": "On", "pre.off": "Off", "pre.0": "Unlimited",
        "bk.title": "Backups next to gameinfo.gi", "bk.none": "No backups yet.",
        "bk.create": "Create backup now", "bk.restore": "Restore selected", "bk.created": "Backup created: {path}",
        "bk.pick": "Select a backup from the list.", "bk.confirm": "Restore {name}? The current file is backed up first.",
        "busy": "Working…", "done": "Done.",
        "demo": "DEMO MODE · sample files",
        "cfg.sqooky": "Sqooky's OptimizationLock (recommended)", "cfg.boot": "Boot's Maximum FPS",
        "cfg.kaiz": "Kaizuchaneru's Minimum Spec", "cfg.performance": "Sqooky's Max FPS (best performance)",
        "cfg.piggy": "Piggy's Config", "cfg.eskay": "Eskay's Config (Sqooky fork)", "cfg.clean": "Clean / near-vanilla",
        "example": "# Lines starting with # are ignored.\n\n# Lock values:\nfps_max 144\nr_aspectratio 2.4\n\n# Force commented out:\n// r_farz\n",
    },
}


def detect_lang() -> str:
    code = (os.environ.get("LANG") or os.environ.get("LC_ALL") or "").lower()
    if not code:
        try:
            code = (locale.getlocale()[0] or "").lower()
        except Exception:
            code = ""
    if not code and os.name == "nt":
        try:
            import ctypes
            return "pt" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x16 else "en"
        except Exception:
            pass
    return "pt" if code.startswith("pt") else "en"


def tr(lang: str, key: str, **kw) -> str:
    text = STR.get(lang, STR["en"]).get(key) or STR["en"].get(key) or key
    return text.format(**kw) if kw else text
