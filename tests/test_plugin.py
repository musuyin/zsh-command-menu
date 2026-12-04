import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class PluginTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="zcm-test-")
        self.addCleanup(self.temporary.cleanup)
        self.home = Path(self.temporary.name)
        self.bin = self.home / "bin"
        self.bin.mkdir()
        fake = self.bin / "fzf"
        fake.write_text(
            "#!/usr/bin/env python3\n"
            "import json, os, sys\n"
            "from pathlib import Path\n"
            "Path(os.environ['ZCM_TEST_ARGS']).write_text(json.dumps(sys.argv[1:]))\n"
            "rows = [row for row in sys.stdin.buffer.read().split(b'\\0') if row]\n"
            "if os.environ.get('ZCM_TEST_CANCEL'): sys.exit(130)\n"
            "selector = os.environ.get('ZCM_TEST_SELECTOR', '').encode()\n"
            "rows = [row for row in rows if selector in row]\n"
            "if not rows: sys.exit(1)\n"
            "sys.stdout.buffer.write(rows[0] + b'\\0')\n"
        )
        fake.chmod(0o700)
        self.env = {
            **os.environ,
            "HOME": str(self.home),
            "XDG_CONFIG_HOME": str(self.home / "config"),
            "PATH": str(self.bin) + os.pathsep + os.environ["PATH"],
            "ZCM_TEST_PLUGIN": str(ROOT / "zsh-command-menu.plugin.zsh"),
            "ZCM_TEST_ARGS": str(self.home / "fzf-args.json"),
        }
        for name in tuple(self.env):
            if name.startswith("ZCM_") and not name.startswith("ZCM_TEST_"):
                self.env.pop(name)

    def run_shell(self, script, expected=0, before=""):
        setup = (
            'HISTFILE="$HOME/history"\nHISTSIZE=100\nSAVEHIST=100\n'
            + before
            + '\nsource "$ZCM_TEST_PLUGIN"\n'
        )
        result = subprocess.run(
            ["zsh", "-dfic", setup + script],
            env=self.env, capture_output=True, timeout=15,
        )
        self.assertEqual(result.returncode, expected, result.stderr.decode())
        return result

    def test_loading_does_not_create_config_or_change_history_settings(self):
        result = self.run_shell("print -r -- $HISTSIZE $SAVEHIST; print -r -- $HISTFILE")
        self.assertIn(b"100 100\n", result.stdout)
        self.assertIn(str(self.home / "history").encode(), result.stdout)
        self.assertFalse((self.home / "config").exists())

    def test_noninteractive_loading_has_no_effect(self):
        result = subprocess.run(
            ["zsh", "-dfc", 'source "$ZCM_TEST_PLUGIN"; (( $+functions[zcm] == 0 ))'],
            env=self.env, capture_output=True, timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, b"")

    def test_up_and_down_cover_both_terminal_sequences(self):
        result = self.run_shell(
            "for keymap in emacs viins; do\n"
            "  bindkey -M $keymap '^[[A'; bindkey -M $keymap '^[OA'\n"
            "  bindkey -M $keymap '^[[B'; bindkey -M $keymap '^[OB'\n"
            "done\n"
        )
        self.assertEqual(result.stdout.count(b"_zcm_up_widget"), 4)
        self.assertEqual(result.stdout.count(b"_zcm_down_widget"), 4)

    def test_unload_restores_custom_bindings_after_repeated_loading(self):
        before = "bindkey -M emacs '^[[A' backward-word\n"
        result = self.run_shell(
            "source \"$ZCM_TEST_PLUGIN\"; zcm unload; bindkey -M emacs '^[[A'",
            before=before,
        )
        self.assertTrue(result.stdout.rstrip().endswith(b"backward-word"))

    def test_unload_preserves_later_changes_by_other_plugins(self):
        result = self.run_shell(
            "bindkey -M emacs '^[[A' forward-word; zcm unload; bindkey -M emacs '^[[A'"
        )
        self.assertTrue(result.stdout.rstrip().endswith(b"forward-word"))

    def test_bindings_can_be_disabled(self):
        result = self.run_shell(
            "bindkey -M emacs '^[[A'", before="ZCM_BIND_ARROWS=0\n"
        )
        self.assertNotIn(b"_zcm_up_widget", result.stdout)

    def test_history_keeps_newest_unique_commands_and_multiline_text(self):
        result = self.run_shell(
            "print -s -- FIRST; print -s -- SECOND; print -s -- FIRST\n"
            "print -s -- $'printf MULTI\\nprintf LINE_TWO'\n"
            "print -s -- CURRENT_TEST_EVENT\n_zcm_history_candidates"
        )
        rows = [row.split(b"\t", 1)[1] for row in result.stdout.split(b"\0") if row]
        self.assertEqual(rows.count(b"FIRST"), 1)
        self.assertLess(rows.index(b"FIRST"), rows.index(b"SECOND"))
        self.assertIn(b"printf MULTI\nprintf LINE_TWO", rows)

    def test_init_uses_generic_examples_and_does_not_overwrite(self):
        self.run_shell("zcm init")
        commands = self.home / "config/zsh-command-menu/commands.tsv"
        self.assertIn("Git status\tgit status --short", commands.read_text())
        commands.write_text("Personal\tprintf PERSONAL\n")
        self.run_shell("zcm init")
        self.assertEqual(commands.read_text(), "Personal\tprintf PERSONAL\n")

    def test_add_preserves_quotes_variables_and_leading_spaces(self):
        result = self.run_shell(
            "zcm add 'Exact command' '  printf \"%s\\n\" \"$HOME\"'; _zcm_saved_candidates"
        )
        self.assertEqual(
            result.stdout, b'Exact command\t  printf "%s\\n" "$HOME"\0'
        )

    def test_add_rejects_multiline_records(self):
        result = self.run_shell("zcm add $'bad\\nlabel' 'printf BAD'", expected=2)
        self.assertIn(b"Usage:", result.stderr)
        self.assertFalse((self.home / "config").exists())

    def test_selection_preserves_command_text_without_execution(self):
        marker = self.home / "must-not-exist"
        self.env["ZCM_TEST_MARKER"] = str(marker)
        result = self.run_shell(
            r'''zcm add 'Literal' 'printf "%s\n" "$(touch "$ZCM_TEST_MARKER")"';
_zcm_pick saved; print -rn -- "$_ZCM_SELECTION"'''
        )
        self.assertIn(b"$(touch", result.stdout)
        self.assertFalse(marker.exists())

    def test_menu_has_right_accept_left_cancel_and_keeps_space_free(self):
        self.run_shell("zcm add Label 'printf OK'; _zcm_pick saved 'two words'")
        arguments = json.loads((self.home / "fzf-args.json").read_text())
        self.assertIn("--bind=right:accept,left:abort,enter:ignore", arguments)
        self.assertIn("--query=two words", arguments)
        self.assertNotIn("space:accept", " ".join(arguments))

    def test_cancel_clears_selection_without_error(self):
        self.env["ZCM_TEST_CANCEL"] = "1"
        result = self.run_shell(
            "zcm add Label 'printf OK'; _ZCM_SELECTION=OLD; _zcm_pick saved; "
            "print -r -- \"selection=$_ZCM_SELECTION\""
        )
        self.assertEqual(result.stdout, b"selection=\n")

    def test_editor_supports_paths_with_spaces_and_arguments(self):
        editor = self.home / "editor with spaces"
        log = self.home / "editor-log"
        editor.write_text('#!/bin/zsh\nprintf "%s\n" "$@" > "$ZCM_TEST_EDITOR_LOG"\n')
        editor.chmod(0o700)
        self.env["VISUAL"] = f'"{editor}" --test-flag'
        self.env["ZCM_TEST_EDITOR_LOG"] = str(log)
        self.run_shell("zcm init >/dev/null; zcm edit")
        self.assertEqual(
            log.read_text().splitlines(),
            ["--test-flag", str(self.home / "config/zsh-command-menu/commands.tsv")],
        )

    def test_invalid_confirmation_keys_are_rejected(self):
        result = self.run_shell("", expected=2, before="ZCM_ACCEPT_KEY=space\n")
        self.assertIn(b"Invalid menu keys", result.stderr)

    def test_unknown_action_reports_usage_error(self):
        result = self.run_shell("zcm unknown", expected=2)
        self.assertIn(b"zcm help", result.stderr)


if __name__ == "__main__":
    unittest.main()
