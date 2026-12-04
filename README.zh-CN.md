# zsh-command-menu

在终端中筛选历史命令和自定义命令。选中后先填入输入行，修改参数，再按 Enter 执行。

[English](README.md)

| 按键 | 输入行中 | 列表中 |
| --- | --- | --- |
| ↑ / ↓ | 打开历史列表 | 上下移动 |
| → | 正常移动光标 | 选中并填入输入行，不执行 |
| ← / Esc | 保持原有行为 | 取消，保留原输入 |
| 空格 | 输入空格 | 输入筛选空格 |
| Enter | 执行输入行 | 无动作 |

历史按最近执行的顺序排列，列表隐藏重复项，并支持多行命令。
底部预览仅显示命令文本，不执行命令。编辑多行输入时，方向键仍可在行间移动。
插件读取本地历史，不向服务器发送命令。

## 环境要求

- Zsh 5.8 或更新版本。
- fzf 0.38 或更新版本。fzf 是终端筛选工具。
- macOS 或 Linux 交互式终端。

```sh
# macOS
brew install zsh fzf

# Debian / Ubuntu
sudo apt update
sudo apt install zsh fzf
```

本机验证环境为 macOS、Zsh 5.9、fzf 0.75.0。GitHub 工作流配置了 Linux 和 macOS 测试。

## 直接安装

将 `YOUR_USERNAME` 替换为 GitHub 仓库所有者：

```sh
git clone https://github.com/YOUR_USERNAME/zsh-command-menu.git \
  "${XDG_DATA_HOME:-$HOME/.local/share}/zsh-command-menu"
```

在 `~/.zshrc` 末尾加入：

```zsh
source "${XDG_DATA_HOME:-$HOME/.local/share}/zsh-command-menu/zsh-command-menu.plugin.zsh"
```

将它放在其他设置方向键的插件之后。重新打开终端，或运行 `source ~/.zshrc`。
也可以下载 ZIP，解压后加载其中的 `zsh-command-menu.plugin.zsh` 文件。

## Oh My Zsh 安装

```sh
git clone https://github.com/YOUR_USERNAME/zsh-command-menu.git \
  "${ZSH_CUSTOM:-$HOME/.oh-my-zsh/custom}/plugins/zsh-command-menu"
```

把 `zsh-command-menu` 加入已有的 `plugins` 列表，放在其他设置方向键的插件之后，然后重开终端。

## 使用历史列表

1. 在输入行按 ↑ 或 ↓。
2. 输入筛选词，可以包含空格。
3. 用 ↑ / ↓ 移动。
4. 按 → 填入输入行。
5. 修改名称、路径或参数。
6. 按 Enter 执行。

列表中的 Enter 无效。← 或 Esc 取消。打开列表前输入的部分命令会成为初始筛选词。
也可以运行 `zcm history` 或 `zcm history 'git log'`。

插件保留原有的历史设置。如果历史没有保存，可在加载插件前配置：

```zsh
HISTFILE=${HISTFILE:-$HOME/.zsh_history}
HISTSIZE=10000
SAVEHIST=10000
```

## 自定义命令

```zsh
zcm init
zcm add '本地 HTTP 服务' 'python3 -m http.server PORT'
zcm commands
zcm edit
```

选中命令后，把 `PORT` 改为实际端口再执行。添加命令时用单引号，避免提前展开变量或命令替换。
`zcm edit` 依次使用 `VISUAL`、`EDITOR`、`nano`。
默认文件为 `~/.config/zsh-command-menu/commands.tsv`；设置 `XDG_CONFIG_HOME` 时使用该目录。
每行由标签、制表符、命令组成。以 `#` 开头的行为注释。
加载插件不会自动创建文件，`zcm init` 不覆盖已有文件。

## 配置与卸载

在加载插件前设置：

```zsh
ZCM_HEIGHT='80%'
ZCM_PREVIEW_LINES=3
ZCM_COMMANDS_FILE="$HOME/.config/zsh-command-menu/commands.tsv"
ZCM_ACCEPT_KEY='right'
ZCM_CANCEL_KEY='left'
ZCM_BIND_ARROWS=1
ZCM_KEYMAPS=(emacs viins)
```

确认键支持 `right`、`tab`、`ctrl-y`；取消键支持 `left`、`esc`、`ctrl-g`。
设置 `ZCM_BIND_ARROWS=0` 可保留原方向键，通过 `zcm history` 手动打开列表。

默认左右键有菜单动作，不能移动筛选文本中的光标。若需要正常左右移动，可改为：

```zsh
ZCM_ACCEPT_KEY='tab'
ZCM_CANCEL_KEY='ctrl-g'
```

`zcm unload` 恢复加载前的方向键绑定。重新加载插件或运行 `zcm bind` 可再次启用。
卸载时会保留其他插件在本插件加载后设置的绑定。

## 测试

测试需要 Python 3；插件运行不需要 Python。

```sh
zsh -n zsh-command-menu.plugin.zsh
zsh -n lib/command-menu.zsh
python3 -m unittest discover -s tests -v
ZCM_TEST_PTY=1 python3 -m unittest discover -s tests -v
```

开发和发布步骤见 [CONTRIBUTING.md](CONTRIBUTING.md)。许可证为 [Apache 2.0](LICENSE)。
