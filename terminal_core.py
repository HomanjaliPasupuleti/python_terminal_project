#!/usr/bin/env python3
"""terminal_core.py
A self-contained CLI terminal implemented in Python.
Features:
 - built-in commands: ls, cd, pwd, mkdir, rmdir, rm, touch, cat, mv, cp, echo
 - system info: cpu, mem, ps (list processes)
 - help, exit
 - error handling
 - command history and simple tab completion (using prompt_toolkit)
 - optional natural language handler (simple rule-based)
"""

import os
import shlex
import sys
import subprocess
import psutil
from pathlib import Path
from prompt_toolkit import PromptSession
from prompt_toolkit.completion import Completer, Completion
from prompt_toolkit.history import InMemoryHistory

HOME = Path.home()
CWD = Path.cwd()

class FSCompleter(Completer):
    def get_completions(self, document, complete_event):
        text = document.text_before_cursor
        # If user typing a path-like token, complete filenames
        try:
            tokens = shlex.split(text)
        except Exception:
            tokens = text.split()
        last = tokens[-1] if tokens else ''
        if last.startswith(''):
            # Expand ~ and env vars
            expanded = os.path.expanduser(os.path.expandvars(last))
            base = os.path.dirname(expanded) or '.'
            try:
                for name in os.listdir(base):
                    if name.startswith(os.path.basename(expanded)):
                        yield Completion(name, start_position=-len(os.path.basename(last)))
            except Exception:
                return


def run_command(cmd_line):
    global CWD
    cmd_line = cmd_line.strip()
    if not cmd_line:
        return ''
    # basic shell split
    try:
        args = shlex.split(cmd_line)
    except Exception:
        args = cmd_line.split()
    cmd = args[0]

    # builtins
    try:
        if cmd in ('exit', 'quit'):
            print('Bye!')
            sys.exit(0)

        if cmd == 'pwd':
            return str(CWD)

        if cmd == 'cd':
            target = args[1] if len(args) > 1 else str(HOME)
            target = os.path.expanduser(os.path.expandvars(target))
            new = (CWD / target) if not os.path.isabs(target) else Path(target)
            new = new.resolve()
            if new.exists() and new.is_dir():
                CWD = new
                os.chdir(str(CWD))
                return ''
            else:
                return f"cd: no such directory: {target}"

        if cmd in ('ls', 'dir'):
            path = args[1] if len(args) > 1 else '.'
            path = os.path.expanduser(os.path.expandvars(path))
            p = (CWD / path) if not os.path.isabs(path) else Path(path)
            if p.is_dir():
                items = sorted(os.listdir(p))
                return '\n'.join(items)
            elif p.exists():
                return p.name
            else:
                return f"ls: cannot access '{path}': No such file or directory"

        if cmd == 'mkdir':
            for d in args[1:]:
                p = (CWD / d) if not os.path.isabs(d) else Path(d)
                p.mkdir(parents=True, exist_ok=False)
            return ''

        if cmd in ('rmdir', 'rmdirr'):
            out = []
            for d in args[1:]:
                p = (CWD / d) if not os.path.isabs(d) else Path(d)
                try:
                    p.rmdir()
                except Exception as e:
                    out.append(f"rmdir: {e}")
            return '\n'.join(out)

        if cmd == 'rm':
            # dangerous: supports files and directories with -r
            recursive = False
            targets = []
            for a in args[1:]:
                if a == '-r':
                    recursive = True
                else:
                    targets.append(a)
            out = []
            for t in targets:
                p = (CWD / t) if not os.path.isabs(t) else Path(t)
                if p.is_dir():
                    if recursive:
                        for child in p.rglob('*'):
                            try:
                                if child.is_file():
                                    child.unlink()
                            except Exception:
                                pass
                        try:
                            p.rmdir()
                        except Exception as e:
                            out.append(str(e))
                    else:
                        out.append(f"rm: {t}: is a directory (use -r to remove)")
                elif p.exists():
                    try:
                        p.unlink()
                    except Exception as e:
                        out.append(str(e))
                else:
                    out.append(f"rm: cannot remove '{t}': No such file or directory")
            return '\n'.join(out)

        if cmd == 'touch':
            for f in args[1:]:
                p = (CWD / f) if not os.path.isabs(f) else Path(f)
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text('') if not p.exists() else None
            return ''

        if cmd == 'cat':
            out = []
            for f in args[1:]:
                p = (CWD / f) if not os.path.isabs(f) else Path(f)
                if p.exists() and p.is_file():
                    out.append(p.read_text())
                else:
                    out.append(f"cat: {f}: No such file or is not a file")
            return '\n'.join(out)

        if cmd == 'mv' or cmd == 'rename':
            if len(args) < 3:
                return 'mv: missing file operand'
            src = (CWD / args[1]) if not os.path.isabs(args[1]) else Path(args[1])
            dst = (CWD / args[2]) if not os.path.isabs(args[2]) else Path(args[2])
            src.rename(dst)
            return ''

        if cmd == 'cp':
            if len(args) < 3:
                return 'cp: missing file operand'
            import shutil
            src = (CWD / args[1]) if not os.path.isabs(args[1]) else Path(args[1])
            dst = (CWD / args[2]) if not os.path.isabs(args[2]) else Path(args[2])
            if src.is_dir():
                shutil.copytree(src, dst)
            else:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
            return ''

        if cmd == 'echo':
            return ' '.join(args[1:])

        # system commands
        if cmd == 'cpu':
            return f"CPU cores: {psutil.cpu_count(logical=True)}\nCPU percent: {psutil.cpu_percent(interval=0.1)}%"

        if cmd == 'mem' or cmd == 'memory':
            vm = psutil.virtual_memory()
            return f"Total: {vm.total}\nAvailable: {vm.available}\nUsed: {vm.used}\nPercent: {vm.percent}%"

        if cmd == 'ps':
            procs = []
            for p in psutil.process_iter(['pid', 'name', 'username']):
                try:
                    procs.append(f"{p.info['pid']:6d} {p.info['name'][:25]:25s} {p.info.get('username','')}")
                except Exception:
                    pass
            return '\n'.join(procs[:1000])

        if cmd == 'help':
            return HELP_TEXT

        # Fallback: try to run as a subprocess (safe for many commands)
        proc = subprocess.Popen(args, cwd=str(CWD), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        out, err = proc.communicate(timeout=10)
        if err:
            return err + (('\n' + out) if out else '')
        return out

    except Exception as e:
        return f"Error: {e}"


HELP_TEXT = '''Available commands (built-in):
  ls [path]      - list directory
  cd [dir]       - change directory
  pwd             - print working directory
  mkdir <dir>     - create directory
  rmdir <dir>     - remove empty directory
  rm [-r] <path>  - remove file or directory
  touch <file>    - create empty file
  cat <file>      - display file contents
  mv <src> <dst>  - move/rename
  cp <src> <dst>  - copy
  echo <text>     - print text
  cpu             - show basic cpu info
  mem             - show memory info
  ps              - list processes
  help            - this help text
  exit            - quit

Optional: type natural language commands (limited support) like:
  "create a folder test and move file1.txt into it"
'''


# small naive natural language handler (rule-based)
import re

def nl_to_cmd(nl):
    nl = nl.lower().strip()
    # create folder X and move Y into it
    m = re.match(r"create (a )?folder (?P<dir>\w+) (and )?move (?P<file>\S+) (into|to) (it)?", nl)
    if m:
        d = m.group('dir')
        f = m.group('file')
        return f"mkdir {shlex.quote(d)} && mv {shlex.quote(f)} {shlex.quote(d)}"
    # simple: "list files in folder X"
    m = re.match(r"list files in (folder )?(?P<dir>\S+)", nl)
    if m:
        d = m.group('dir')
        return f"ls {shlex.quote(d)}"
    return None


def main_cli():
    print('Python Terminal - type help for commands. Ctrl+D to exit.')
    session = PromptSession(history=InMemoryHistory(), completer=FSCompleter())
    while True:
        try:
            inp = session.prompt(f'{os.getcwd()} $ ')
        except (KeyboardInterrupt, EOFError):
            print('\nExiting...')
            break
        # handle && chaining
        parts = [p.strip() for p in inp.split('&&') if p.strip()]
        out = ''
        for p in parts:
            # NL support
            if not p:
                continue
            if not p.split()[0] in ('ls','cd','pwd','mkdir','rmdir','rm','touch','cat','mv','cp','echo','cpu','mem','ps','help','exit'):
                # attempt NL parse
                nl_cmd = nl_to_cmd(p)
                if nl_cmd:
                    p = nl_cmd
            try:
                res = run_command(p)
                if res:
                    print(res)
            except SystemExit:
                raise
            except Exception as e:
                print(f'Error: {e}')


if __name__ == '__main__':
    main_cli()