"""Only map common normal-mode actions. Panels stay with the IDE keymap."""

from .model import Values

ACTIONS = {
    "definition": "GotoDeclaration",
    "documentation": "QuickJavaDoc",
    "rename": "RenameElement",
    "fix": "ShowIntentionActions",
    "format": "ReformatCode",
    "files": "GotoFile",
    "grep": "FindInPath",
    "actions": "GotoAction",
    "usages": "FindUsages",
    "nextError": "GotoNextError",
    "prevError": "GotoPreviousError",
    "TestNearest": "RunClass",
    "TestDebug": "DebugClass",
    "RunProject": "Run",
    "DebugProject": "Debug",
}


def config(values: Values) -> str:
    lines = [
        'let mapleader = " "',
        "set clipboard+=unnamedplus",
        "set incsearch hlsearch ignorecase smartcase",
    ]
    for key, action in ACTIONS.items():
        for chord in values["keybindings.neovim." + key]:
            if chord.startswith("<M-") and chord[3:4].isdigit():
                continue
            lines.append(f"nmap {chord} <Action>({action})")
    return "\n".join(lines) + "\n"
