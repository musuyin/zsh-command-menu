# Contribute to zsh-command-menu

Keep commands as text until the user runs them at the prompt.
Selection, preview, and cancellation must not run command text.
Preserve existing shell settings and unrelated key bindings.
Use generic examples. Keep personal command lists and credentials outside the repository.

## Validate a change

1. Run the syntax check.
2. Run the unit tests.
3. Run interactive tests when you change menu keys or terminal behavior.

```sh
zsh -n zsh-command-menu.plugin.zsh
zsh -n lib/command-menu.zsh
python3 -m unittest discover -s tests -v
ZCM_TEST_PTY=1 python3 -m unittest discover -s tests -v
```

The interactive tests use a pseudo-terminal, temporary history, and temporary saved commands.
They do not load your `.zshrc` or run selected command text.

## Publish the initial repository

Authenticate GitHub CLI and create a repository under your chosen account.
Before publishing, review the license and files you will commit.

```sh
gh auth login --hostname github.com
git init -b main
git add .
git commit -m "Add zsh command menus"
gh repo create zsh-command-menu --public --source=. --remote=origin --push
```

Replace `YOUR_USERNAME` in both README files with the repository owner.
Run the checks before you create a release tag. GitHub provides ZIP downloads for commits and tags.
