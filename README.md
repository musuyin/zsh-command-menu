# zsh-command-menu

Browse Zsh history and saved commands in a searchable terminal menu.
Select a command, edit it at your prompt, then press Enter to run it.

[简体中文](README.zh-CN.md)

| Key | At the prompt | Inside the menu |
| --- | --- | --- |
| Up / Down | Open history | Move between commands |
| Right | Standard cursor movement | Select and insert the command |
| Left / Esc | Standard shell behavior | Cancel and keep your input |
| Space | Type a space | Type a search space |
| Enter | Run your input | No action |

The history list shows recent commands first and hides duplicates.
The preview shows the selected command without running it.
Multiline commands keep their line breaks. Arrow keys still move between lines when you edit multiline input.
The plugin reads local history. It does not send commands to a server.

## Requirements

- Zsh 5.8 or later.
- fzf 0.38 or later. fzf is a terminal search tool.
- macOS or Linux with an interactive terminal.

Install the dependencies:

```sh
# macOS
brew install zsh fzf

# Debian or Ubuntu
sudo apt update
sudo apt install zsh fzf
```

Local validation uses Zsh 5.9 and fzf 0.75.0 on macOS.
The workflow also runs tests on Linux and macOS when you push to GitHub.

## Install directly

Replace `YOUR_USERNAME` with the GitHub repository owner.

```sh
git clone https://github.com/YOUR_USERNAME/zsh-command-menu.git \
  "${XDG_DATA_HOME:-$HOME/.local/share}/zsh-command-menu"
```

Add this line near the end of `~/.zshrc`:

```zsh
source "${XDG_DATA_HOME:-$HOME/.local/share}/zsh-command-menu/zsh-command-menu.plugin.zsh"
```

Load this plugin after other plugins that change arrow-key bindings.
Open a new terminal, or run `source ~/.zshrc`.

If you download a ZIP archive, extract it and source its `zsh-command-menu.plugin.zsh` file.

## Install with Oh My Zsh

```sh
git clone https://github.com/YOUR_USERNAME/zsh-command-menu.git \
  "${ZSH_CUSTOM:-$HOME/.oh-my-zsh/custom}/plugins/zsh-command-menu"
```

Add `zsh-command-menu` to your existing `plugins` list in `~/.zshrc`.
Place it after plugins that configure arrow keys. Then open a new terminal.

## Use history

1. Press Up or Down at your prompt.
2. Type text to filter the list. Spaces work in the search.
3. Use Up and Down to select a command.
4. Press Right to insert the command at your prompt.
5. Edit its names, paths, or options.
6. Press Enter to run it.

Press Left or Esc to cancel. Enter does nothing inside the menu.
If you type part of a command before opening history, that text becomes the initial search.

You can also run `zcm history` or `zcm history 'git log'`.

The plugin uses your current shell history settings. It does not change `HISTFILE`, `HISTSIZE`, or `SAVEHIST`.
If history does not persist, configure these variables in `~/.zshrc` before loading the plugin:

```zsh
HISTFILE=${HISTFILE:-$HOME/.zsh_history}
HISTSIZE=10000
SAVEHIST=10000
```

## Use saved commands

Create the saved-command file and add an entry:

```zsh
zcm init
zcm add 'Run a local server' 'python3 -m http.server PORT'
zcm commands
```

Replace `PORT` at your prompt before you run the command.
Use single quotes when adding commands to keep variables and command substitutions as text.

Run `zcm edit` to edit the list. It uses `VISUAL`, then `EDITOR`, then `nano`.
The default file is `~/.config/zsh-command-menu/commands.tsv`, or the directory set by `XDG_CONFIG_HOME`.
Each line contains a label, a tab, and one command. Lines starting with `#` are comments.
`zcm init` keeps an existing file. Loading the plugin does not create files.

## Configure the plugin

Set these variables before sourcing the plugin:

```zsh
ZCM_HEIGHT='80%'
ZCM_PREVIEW_LINES=3
ZCM_COMMANDS_FILE="$HOME/.config/zsh-command-menu/commands.tsv"
ZCM_ACCEPT_KEY='right'
ZCM_CANCEL_KEY='left'
ZCM_BIND_ARROWS=1
ZCM_KEYMAPS=(emacs viins)
```

| Setting | Supported values |
| --- | --- |
| `ZCM_ACCEPT_KEY` | `right`, `tab`, `ctrl-y` |
| `ZCM_CANCEL_KEY` | `left`, `esc`, `ctrl-g` |
| `ZCM_BIND_ARROWS` | `1` binds arrows; `0` keeps your bindings |
| `ZCM_KEYMAPS` | Existing Zsh keymap names; default: `emacs viins` |

Right and Left have menu actions by default. They cannot move the cursor inside the search text.
Use `ZCM_ACCEPT_KEY='tab'` and `ZCM_CANCEL_KEY='ctrl-g'` if you want normal horizontal cursor movement in the search.

Run `zcm unload` to restore previous arrow-key bindings. Re-source the plugin or run `zcm bind` to enable them again.
Bindings changed by another plugin after loading are kept during unload.

## Test and contribute

Python 3 is needed for tests. It is not a runtime dependency.

```sh
zsh -n zsh-command-menu.plugin.zsh
zsh -n lib/command-menu.zsh
python3 -m unittest discover -s tests -v

# Include interactive tests with the installed fzf binary.
ZCM_TEST_PTY=1 python3 -m unittest discover -s tests -v
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for development and publishing steps.

## License

[Apache 2.0](LICENSE)
