#!/usr/bin/env python3
"""Read which repository each blocked `gh` call in a shell command targets.

`targets()` raises `Unreadable` for any form it cannot follow, so that the minutes gate fails closed.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, List, Optional, Tuple


class Unreadable(Exception):
    """The target repository cannot be read from the command text."""


@dataclass
class Word:
    text: str = ""  # quote marks removed
    plain: str = ""  # `text` with each $(...) emptied; the commands inside are separate segments
    bare: str = ""  # unquoted characters only
    literal: bool = True  # holds no shell expansion
    split: bool = False  # holds an unquoted expansion, which can add arguments
    backslash: bool = False  # holds an unquoted backslash

    def add(self, chars: str, bare: bool = False) -> None:
        self.text += chars
        self.plain += chars
        if bare:
            self.bare += chars


@dataclass
class Segment:
    """One simple command and the operator after it."""
    nested: bool
    words: List[Word] = field(default_factory=list)
    sep: str = ""
    heredoc: str = ""
    piped: bool = False  # the operator before it was `|`
    expands: bool = False  # an unquoted heredoc of it holds an expansion


HEREDOC = re.compile(r"<<(-?)[ \t]*(['\"]?)\\?([\w.-]+)\2")
EXPANDS = re.compile(r"[\w{?@*#$!]")
BODY_EXPANDS = re.compile(r"\$[\w{(?@*#$!]|`")
MAX_DEPTH = 20


def _read_heredocs(text: str, i: int, pending: List[Tuple[Segment, str, bool, bool]]) -> int:
    for segment, delimiter, strip_tabs, quoted in pending:
        while True:
            if i >= len(text):
                raise Unreadable("a heredoc has no end line")
            end = text.find("\n", i)
            end = len(text) if end < 0 else end
            line, i = text[i:end], end + 1
            if (line.lstrip("\t") if strip_tabs else line) == delimiter:
                break
            segment.heredoc += line + "\n"
            if not quoted and BODY_EXPANDS.search(line):
                segment.expands = True
    pending.clear()
    return i


def _scan(text: str, i: int, posix: bool, out: List[Segment], depth: int) -> int:
    """Append the segments from `i` to `out`. Return the index after the closing `)` when nested."""
    if depth > MAX_DEPTH:
        raise Unreadable("command substitutions nest too deep")
    segment = Segment(nested=depth > 0)
    word: Optional[Word] = None
    pending: List[Tuple[Segment, str, bool, bool]] = []
    parens = 0
    size = len(text)

    def current() -> Word:
        nonlocal word
        if word is None:
            word = Word()
            segment.words.append(word)
        return word

    def end_segment(sep: str) -> None:
        nonlocal segment, word
        word = None
        if segment.words:
            segment.sep = sep
            out.append(segment)
            segment = Segment(nested=depth > 0, piped=sep == "|")

    def substitution(start: int, unquoted: bool) -> int:
        end = _scan(text, start + 2, posix, out, depth + 1)
        w = current()
        w.text += text[start:end]
        w.plain += "$()"
        w.literal = False
        w.split = w.split or unquoted
        return end

    def double_quoted(j: int) -> int:
        w = current()
        escape = "\\" if posix else "`"
        while j < size:
            c = text[j]
            if c == '"':
                return j + 1
            if c == escape and j + 1 < size and (not posix or text[j + 1] in '$`"\\\n'):
                if text[j + 1] != "\n":
                    w.add(text[j + 1])
                j += 2
            elif text.startswith("$(", j):
                j = substitution(j, unquoted=False)
            else:
                if (c == "$" and EXPANDS.match(text, j + 1)) or (posix and c == "`"):
                    w.literal = False
                w.add(c)
                j += 1
        raise Unreadable("a quote is not closed")

    while i < size:
        c, two = text[i], text[i:i + 2]
        # PowerShell paths can end in a backslash, so there a continuation backslash must stand alone.
        if two == "`\n" or (two == "\\\n" and (posix or word is None)):
            i += 2
        elif c in " \t\r":
            word = None
            i += 1
        elif c == "#" and word is None:
            end = text.find("\n", i)
            i = size if end < 0 else end
        elif c == "\n":
            end_segment(c)
            i = _read_heredocs(text, i + 1, pending)
        elif two in ("&&", "||"):
            end_segment(two)
            i += 2
        elif c == "&" and (text[i + 1:i + 2] == ">" or (word and word.bare.endswith((">", "<")))):
            current().add(c, bare=True)
            i += 1
        elif c in ";|&":
            end_segment(c)
            i += 1
        elif c in "()":
            if c == ")" and depth and not parens:
                end_segment("")
                if pending:
                    raise Unreadable("a heredoc has no end line")
                return i + 1
            parens += 1 if c == "(" else -1
            word = None
            current().add(c, bare=True)
            word = None
            i += 1
        elif text.startswith("<<<", i):
            current().add("<<<", bare=True)
            i += 3
        elif two == "<<":
            found = HEREDOC.match(text, i)
            if not found:
                raise Unreadable("a heredoc delimiter is not readable")
            quoted = bool(found[2]) or "\\" in found[0]
            pending.append((segment, found[3], bool(found[1]), quoted))
            word = None
            i = found.end()
        elif not posix and two in ("@'", '@"') and text[i + 2:i + 3] == "\n":
            end = text.find(f"\n{two[1]}@", i + 2)
            if end < 0:
                raise Unreadable("a here-string is not closed")
            body = text[i + 3:end]
            current().add(body)
            if two[1] == '"' and "$" in body:
                current().literal = False
            i = end + 3
        elif c == "'":
            end = text.find("'", i + 1)
            if end < 0:
                raise Unreadable("a quote is not closed")
            current().add(text[i + 1:end])
            i = end + 1
        elif c == '"':
            i = double_quoted(i + 1)
        elif two == "$(":
            i = substitution(i, unquoted=True)
        else:
            w = current()
            if c == "`" or (c == "$" and EXPANDS.match(text, i + 1)):
                w.literal, w.split = False, True
            if c == "\\":
                w.backslash = True
            if posix and c == "\\" and i + 1 < size:
                w.add(text[i + 1])
                i += 2
            else:
                w.add(c, bare=True)
                i += 1
    if depth:
        raise Unreadable("a command substitution is not closed")
    end_segment("")
    if pending:
        raise Unreadable("a heredoc has no end line")
    return size


# Environment variables that point gh (or the git it calls) at another repository.
REPO_ENV = re.compile(r"\b(?:GH_(?:REPO|HOST|CONFIG_DIR)|GIT_(?:DIR|WORK_TREE|COMMON_DIR))\b")
DIR_COMMANDS = {"cd", "chdir", "pushd", "popd", "set-location", "push-location", "pop-location"}
# Command words that move the shell, or run text the gate does not see.
CHANGERS = DIR_COMMANDS | {"sl", "source", ".", "eval", "iex", "invoke-expression"}
# Programs that add arguments from elsewhere, or run the command somewhere else.
REDIRECTORS = {"xargs", "find", "parallel", "ssh", "wsl"}
PREFIXES = {"(", ")", "{", "}", "!", "if", "then", "elif", "else", "while", "until", "do", "time",
            "command", "builtin"}
SHELLS = {"bash", "sh", "zsh", "dash", "ksh", "pwsh", "powershell", "cmd", "ssh", "wsl", "su"}
# A shell flag whose next word is the script, so the shell does not read its script from a pipe.
SCRIPT_FLAG = re.compile(r"-[a-zA-Z]*c|(?i:-command|/c)")
POWERSHELLS = {"pwsh", "powershell"}  # these also accept a short form of `-Command`
ENV_SETTERS = {"export", "declare", "typeset", "readonly", "local", "set", "env", "setx", "set-item"}
# Text that moves or names the target inside a command the gate does not follow, such as `bash -c`.
MOVES = re.compile(r"(?<![\w-])(?i:cd|chdir|pushd|popd|sl|set-location|push-location)(?![\w-])"
                   r"|--repo\b|--chdir\b|(?i:-workingdirectory)\b|(?<![\w-])-[A-Za-z]*R|(?<![\w-])-C(?!\w)"
                   r"|/pull/\d|\brepos/")
REPO_NAME = re.compile(r"(?:(?:https?://)?(?:www\.)?github\.com/)?[\w.-]+/[\w.-]+/?", re.I)
PR_URL = re.compile(r"https?://([^/]+)/([^/]+/[^/]+)/pull/\d")
API_PATH = re.compile(r"(?:https://api\.github\.com)?/?repos/([^/]+)/([^/?]+)")
# Flags whose next word is free text or a ref, never a repository.
VALUE_FLAGS = {"-t", "--title", "--subject", "-b", "--body", "-F", "--body-file", "-H", "--head",
               "-B", "--base", "-A", "--author-email", "--match-head-commit"}
API_VALUE_FLAGS = {"-f", "-F", "--field", "--raw-field", "-H", "--header", "-q", "--jq", "-t",
                   "--template", "--input", "-X", "--method", "-p", "--preview", "--cache"}


def _command_start(words: List[Word]) -> int:
    """Index of the command word, after keywords and variable assignments."""
    i = 0
    while i < len(words):
        if words[i].text in PREFIXES or re.match(r"[A-Za-z_]\w*\+?=", words[i].bare):
            i += 1
        elif words[i].bare.startswith("$") and i + 1 < len(words) and words[i + 1].text == "=":
            i += 2
        else:
            break
    return i


def _name(word: Word) -> str:
    base = re.split(r"[\\/]", word.text.lstrip("`"))[-1].lower()
    return base[:-4] if base.endswith(".exe") else base


def _builds_script(shell: str, args: List[Word]) -> bool:
    """Whether the shell's script, after a script flag or in a here-string, holds an expansion."""
    for i, word in enumerate(args):
        if word.text.startswith("<<<"):
            script = word if word.text != "<<<" else next(iter(args[i + 1:]), None)
        elif SCRIPT_FLAG.fullmatch(word.text) \
                or (shell in POWERSHELLS and len(word.text) > 1 and "-command".startswith(word.text.lower())):
            script = next((w for w in args[i + 1:] if not w.text.startswith("-")), None)
        else:
            continue
        if script and not script.literal:
            return True
    return False


def _directory(word: Word, base: Optional[str], posix: bool) -> str:
    """The directory that `cd <word>` moves to from `base`."""
    path_text = word.text
    if not word.literal or re.search(r"[*?\[{%]", word.bare) or (posix and word.backslash):
        raise Unreadable(f"the gate cannot expand the directory {word.text!r}")
    if word.bare.startswith("~"):
        if not (path_text == "~" or path_text.startswith(("~/", "~\\"))):
            raise Unreadable(f"the gate cannot expand the directory {word.text!r}")
        path_text = os.path.expanduser(path_text)
    if os.name == "nt" and posix and path_text.startswith("/"):
        drive = re.match(r"/([A-Za-z])(?=/|$)(.*)", path_text)
        if not drive:
            raise Unreadable(f"the gate cannot map the shell path {word.text!r}")
        path_text = f"{drive[1]}:{drive[2] or '/'}"
    path = Path(path_text)
    if not path.is_absolute():
        if os.environ.get("CDPATH") and not path_text.startswith("."):
            raise Unreadable("CDPATH is set, so a relative `cd` is ambiguous")
        path = Path(base or os.getcwd()) / path
    if not path_text or not path.is_dir():
        raise Unreadable(f"{word.text!r} is not a directory")
    return os.path.normpath(path)


def _repo_name(word: Word, value: str) -> str:
    if not word.literal or not REPO_NAME.fullmatch(value):
        raise Unreadable(f"{value!r} is not a literal github.com owner/name")
    return value


def _gh_repos(args: List[Word]) -> List[Optional[str]]:
    """The repositories one blocked `gh` call names. None means the repository of its directory."""
    found: List[Optional[str]] = []
    texts = [word.text for word in args]
    api = next((t for t in texts if not t.startswith("-")), "") == "api"
    merge = "merge" in texts
    path_seen = False
    i = 0
    while i < len(args):
        word, text = args[i], args[i].text
        i += 1
        if text in ("-R", "--repo"):
            if i >= len(args):
                raise Unreadable(f"`{text}` has no value")
            found.append(_repo_name(args[i], args[i].text))
            i += 1
            continue
        attached = re.fullmatch(r"(?:--repo=|-R=?)(.+)", text)
        if attached:
            found.append(_repo_name(word, attached[1]))
            continue
        if re.match(r"-[A-Za-z]*R", text):
            raise Unreadable(f"`{text}` bundles `-R` with other flags")
        if text.startswith("--hostname"):
            raise Unreadable("`--hostname` selects another host")
        if text in (API_VALUE_FLAGS if api else VALUE_FLAGS):
            i += 1
            continue
        if word.split:
            raise Unreadable("an unquoted variable can add arguments to the gh call")
        if merge and not word.literal and not text.startswith("-"):
            raise Unreadable("a variable pull request argument can be a URL in another repository")
        url = PR_URL.match(text)
        if url:
            found.append(_repo_name(word, f"https://{url[1]}/{url[2]}"))
        path = API_PATH.match(text) if api else None
        if path:
            path_seen = True
            if (path[1], path[2]) in (("{owner}", "{repo}"), (":owner", ":repo")):
                found.append(None)
            else:
                found.append(_repo_name(word, f"{path[1]}/{path[2]}"))
    if api and not path_seen:
        raise Unreadable("`gh api` names no repository path")
    return found or [None]


def targets(command: str, base: Optional[str], posix: bool,
            blocked: Callable[[str], bool]) -> Tuple[List[Optional[str]], Optional[str], bool]:
    """Return (repos, directory, moved) for the blocked calls in `command`.

    `repos` lists the named repositories, with None for "the repository of `directory`". `directory`
    is `base` after the leading `cd` commands, and `moved` says that there was at least one.
    """
    segments: List[Segment] = []
    _scan(command.replace("\r\n", "\n"), 0, posix, segments, 0)
    directory, leading = base, []
    for segment in (s for s in segments if not s.nested):
        words = segment.words
        if len(words) != 2 or words[0].text not in ("cd", "Set-Location") \
                or segment.sep not in ("&&", ";", "\n"):
            break
        directory = _directory(words[1], directory, posix)
        leading.append(id(segment))
    # `cd x && y & z` runs the `cd` in a background subshell, so z stays where it was.
    if leading and any(s.sep == "&" for s in segments if not s.nested):
        raise Unreadable("a background `&` can keep the leading `cd` from reaching a later call")

    repos: List[Optional[str]] = []
    wrapped = False  # a blocked call that is not a plain `gh` command runs in `directory`
    for segment in segments:
        if id(segment) in leading:
            continue
        words = segment.words
        if any(REPO_ENV.search(w.bare) for w in words):
            raise Unreadable("the command sets a variable that redirects gh")
        start = _command_start(words)
        name = _name(words[start]) if start < len(words) else ""  # "" for a bare assignment
        args = words[start + 1:]
        first = [w.text for w in args[:2]]
        if name in CHANGERS:
            raise Unreadable(f"`{name}` is not a leading `cd`")
        if name in ENV_SETTERS and any(REPO_ENV.search(w.text) for w in args):
            raise Unreadable("the command sets a variable that redirects gh")
        if (name == "git" and first[:1] == ["remote"] and first[1:] in (["add"], ["set-url"], ["rename"], ["remove"])) \
                or (name == "gh" and first == ["repo", "set-default"]):
            raise Unreadable("the command changes the default repository before it runs")
        if name == "gh":
            joined = " ".join(re.sub(r"[\n;|&]", " ", w.text) for w in words[start:])
            if blocked(joined):
                repos.extend(_gh_repos(args))
            continue
        # A group or loop piped into a shell feeds it text that the checks below treat as data.
        if segment.piped and name in SHELLS \
                and not any(SCRIPT_FLAG.fullmatch(a.text) and b.text != "-" for a, b in zip(args, args[1:])):
            raise Unreadable(f"`{name}` reads its script from a pipe")
        # PowerShell prints a lone variable. A POSIX shell runs it.
        if start < len(words) and not words[start].literal and (posix or args):
            raise Unreadable("a variable or substitution is the command")
        is_data = name in ("cat", "echo", "printf") or (name == "git" and first[:1] in (["commit"], ["tag"]))
        if is_data and segment.sep != "|":
            continue
        # A shell can sit behind a wrapper such as `timeout` or `env`.
        shell = next((i for i in range(start, len(words)) if _name(words[i]) in SHELLS), None)
        if shell is not None and (segment.expands or _builds_script(_name(words[shell]), words[shell + 1:])):
            raise Unreadable(f"`{_name(words[shell])}` gets a script that holds a variable or substitution")
        if any(w.bare == w.text and w.text.lower() in DIR_COMMANDS for w in args):
            raise Unreadable("a directory change is not a leading `cd`")
        text = " ".join(w.text if name in SHELLS else w.plain for w in words) + "\n" + segment.heredoc
        if blocked(text):
            if name in REDIRECTORS or MOVES.search(text) or REPO_ENV.search(text) \
                    or not all(w.literal for w in words[start:]):
                raise Unreadable(f"`{name}` runs a call whose target the gate cannot follow")
            wrapped = True

    # The matcher saw a call that no segment holds, for example in a comment: judge the directory.
    if wrapped or not repos:
        repos.append(None)
    env_repo = os.environ.get("GH_REPO")
    return [repo or env_repo or None for repo in repos], directory, bool(leading)
