# bloodscent

An offline document search engine for humans and AI agents, built in [Blood](https://github.com/anomalyco/blood).

![The window: a search for "lease rent" finds PDF, Word, Excel, email and text files, and shows the matching pages](docs/window.png)

> **Early software**, and Blood itself is pre-alpha. There are [programs for Windows](https://github.com/sergeakeen/bloodscent/releases); on Linux, [build](#build) it yourself. Please [report](https://github.com/sergeakeen/bloodscent/issues) what breaks.

```sh
bloodscent index ~/Documents
bloodscent search invoice march
```

```
/home/you/Documents/bills/plumbing.pdf  (d12)
  page 3
    [Invoice] from Marmaduke Plumbing for [March]
```

- **Reads** PDF, Word (`.docx`), Excel (`.xlsx`), PowerPoint (`.pptx`), saved emails (`.eml`), web pages, Markdown, text and code.
- **Fast.** In 10,000 files with 180 MB of text, the search engine answers most half-typed searches in under a millisecond. That is the engine alone: the time until the window shows the result comes on top and isn't measured yet.
- **Points to the place:** page, slide, sheet, heading or line, not just the file.
- **Never changes your documents.** It only reads them.
- **No network access.** `package.blood` doesn't grant any, so the compiler refuses code that asks for it, dependencies included. The window doesn't use the network either, but it includes Blood's window library, partly written in C, which the compiler can't check this way.
- **One bad file can't stop it.** Documents are read in separate processes; a file that crashes or hangs its reader is listed and skipped.

## Built in Blood

bloodscent has its own search engine, written in Blood: a memory-mapped inverted index with compressed posting lists, BM25 ranking, and score-based pruning that skips files which can't be among the best. The best results for frequent words and word beginnings are worked out in advance.

A second, small index takes up changes, so that searches stay fast while documents change. Phrases are answered from the search engine's own index too.

| Search | Linux documentation: 9,343 files, 44 MB of text | Mixed files: 10,002 files, 181 MB of text |
|---|---:|---:|
| one common word | 0.04 ms (slowest 0.16) | 0.04 ms (slowest 0.09) |
| one rare word | 0.05 ms (0.21) | 0.04 ms (0.22) |
| two words | 0.21 ms (0.42) | 0.24 ms (0.65) |
| three or four words | 0.20 ms (0.66) | 0.24 ms (1.8) |
| half-typed word | 0.34 ms (0.86) | 0.31 ms (1.4) |
| phrase | 0.23 ms (4.2) | 0.38 ms (8.4) |

The median and the slowest of 60 different searches of each kind, each asked for the first time, with the index open. It is the time inside the engine until the 10 best files and the number of all matches are known, without showing them. Measured on 30 December 2026 on a quiet Linux server with an AMD EPYC processor. `bench/run.sh` repeats the first column.

[How the search engine works](docs/how-it-works.md) · [Run the benchmarks](bench/README.md)

## The window

`bloodscent-window` lists the matching files on the left and shows the chosen file's matching passages on the right. Results appear as you type. The arrow keys choose a file, Enter opens it, Escape clears the search.

The buttons under the search field show only one kind of file, such as PDF or Excel. Without a word they list the newest files of that kind.

**Settings** shows the indexed folders and lets you take one out, where the index is and how large, how many files have no searchable text, and whether fast search is ready.

Choose a folder once; while the window is open, it picks up new, changed and deleted files by itself: within seconds in a few thousand files, within about five minutes on a whole drive. Scripts and other files that Windows would run are shown in their folder instead of opened. So far the window is built for Windows only.

## Commands

| Command | What it does |
|---|---|
| `bloodscent index FOLDER...` | Indexes folders, or brings them up to date |
| `bloodscent update` | Brings every indexed folder up to date; only new and changed files are read |
| `bloodscent watch [FOLDER...]` | Keeps the index up to date by itself until you press Ctrl+C |
| `bloodscent search WORDS...` | Finds files, best first |
| `bloodscent grep REGEX [FILTERS]` | Finds lines by a regular expression, also inside PDF and Office files |
| `bloodscent read FILE` | Prints a document's text; `--pages 4-6` or `--lines 10-40` for a part |
| `bloodscent status [--failed]` | Shows what is indexed, or which files have no searchable text and why |
| `bloodscent forget FOLDER` | Removes a folder from the index |
| `bloodscent mcp [FOLDER...]` | Serves search, grep, read and status to an AI agent |

## Searching

| Type | To find |
|---|---|
| `invoice march` | files with both words; if there are none, the closest ones |
| `"net profit"` | the exact phrase (in a shell: `'"net profit"'`) |
| `inv*` | words that start with *inv* |
| `rent -draft` | *rent* but not *draft* |
| `type:pdf,docx` | only these kinds |
| `in:contracts` | only where the path has *contracts* |
| `after:2025-03 before:2026` | by the date the file was changed |

Upper and lower case, accents, and English and Russian word endings don't matter: `договор` finds *договора*. For other languages, end the word with `*`.

## Exact text

`search` finds words; `grep` finds exact text such as numbers, codes and amounts, line by line:

```sh
bloodscent grep 'INV-[0-9]{4}' type:pdf in:bills
```

```
/home/you/Documents/bills/plumbing.pdf  (d12)
  page 3: Our reference: [INV-2041]
```

`-i` ignores upper and lower case, `-w` finds whole words, `-F` takes the pattern as plain text, `-l` only lists the files. The filters above work here too. It reads all the indexed text every time: about 2 seconds for 10,000 files with 180 MB of text.

## For AI agents

`search`, `grep`, `read` and `status` take `--json`. `--max-tokens N` returns whole passages that fit in about N tokens, `--fresh` looks for changed files first, and ids such as `d12` stay the same when a document changes, and its `revision` tells you that it did. Exit status: 0 found, 1 nothing found, 2 wrong usage, 3 failure.

[skill/bloodscent](skill/bloodscent/SKILL.md) teaches an agent to use it; copy the folder to `~/.claude/skills/`. For agents without a shell there is an MCP server. Index the folder first; the server doesn't start without an index:

```sh
bloodscent index ~/Documents/work
claude mcp add documents -- bloodscent mcp ~/Documents/work
```

While it runs, the server picks up new and changed files by itself, usually within a few seconds; `last_check` in its answers says when it last looked. With folders named, it answers only from those. **bloodscent sends nothing anywhere, but an agent passes on what it reads to its own model provider.** An agent that can run commands can also read your files without bloodscent.

## The index

It is a SQLite file, `~/.local/share/bloodscent/index.db` on Linux and `%LOCALAPPDATA%\bloodscent\index.db` on Windows, with one or two files beside it whose names go on with `.words-` and a number. Choose another place with `--db FILE` or `BLOODSCENT_DB`. **The index contains a copy of your documents' text**, so protect it as you would the documents. Expect it to be a bit more than twice as large as the text you index: 413 MB for 180 MB of text.

The `.words-` files make searches fast. They are made from `index.db` and can be deleted at any time: searches then take longer, up to a few tenths of a second, until the next update makes them again.

`bloodscent forget FOLDER`, or **Remove** in the window's settings, takes a folder out and gives its space back to the disk. Two things to know if you do it for privacy:

- Single words of the removed files, without their sentences but with their places, can stay in the full-text table of `index.db` for a while: [Blood's SQLite can't clean that up yet](https://github.com/anomalyco/blood/issues/11862).
- With more than about 1 GB left in the index, the file doesn't get smaller; the space is used again later. The text is overwritten, but bits of it can stay.

To be sure that nothing is left, delete the index and index your folders again.

## Limits

- It finds words, not meanings: *plumber* doesn't find *plumbing*. Russian words that change inside (*жилец*, *жильцов*) count as different words.
- Scanned PDFs and images have no text to find.
- The older Office formats `.doc`, `.xls` and `.ppt` aren't read.
- In web pages only the visible text is read, not scripts, styles or comments.
- Encrypted PDFs are skipped, even those that open without a password. PDFs with a damaged file structure are skipped too.
- Dates in Excel are found only as the numbers Excel stores. Attachments of emails are listed by name, not read. Outlook's `.msg` and `.pst` aren't read.
- Hidden files, symbolic links, `node_modules` and `__pycache__` are left out. So are files that usually hold secrets, such as `prod.env`, `credentials.json` and `secrets.yaml`.
- Only the first 4 MB of text per file is indexed, and files over 200 MB are skipped.
- A phrase that runs from one passage into the next, for example over a page break, isn't found by `search`.
- `grep` looks at one line at a time, and lines in a PDF end where they end on the page. Lookbehind and backreferences aren't supported.
- The index updates by itself only while the window, `bloodscent watch` or `bloodscent mcp` is running.
- After many changes at once, the large `.words-` file is made anew, from the old one and the changes: a few seconds for 10,000 files, longer for more. Until it is done, searches work but take longer. If you close the window meanwhile, it goes on the next time where it was. While it is made, it needs room on the disk twice.

## Build

Needs Blood 0.0.26 and Clang 16 or newer.

```sh
blood test bloodscent
blood build bloodscent.main -o bloodscent
```

### Windows

The command-line program builds on Windows itself. Install [Blood](https://github.com/anomalyco/blood/blob/dev/docs/windows-bootstrap.md#install-it), [LLVM](https://github.com/llvm/llvm-project/releases) and the Visual Studio Build Tools with C++ and a Windows SDK, then in PowerShell:

```powershell
git clone https://github.com/sergeakeen/bloodscent.git
cd bloodscent
blood build bloodscent.main -o bloodscent.exe
```

If `blood` isn't found, close all Terminal windows and open a new one.

**The window can't be built on Windows yet**, because of [a fault in Blood 0.0.26](https://github.com/anomalyco/blood/issues/214). On Linux, `./build-windows.sh` makes both `bloodscent.exe` and `bloodscent-window.exe`. It also needs Zig 0.17 and Python 3.

The programs need Windows 10 or 11 and a processor with AVX2.

### Tests

`blood test --engine vm bloodscent.window` tests the window's logic.

## More

- [How it works](docs/how-it-works.md): reading, the search index, ranking, and keeping up with changes
- [Contributing](CONTRIBUTING.md): the source files, the tests, and what fits the project
- [Benchmarks](bench/README.md): bloodscent beside Tantivy and SQLite FTS5, to run yourself
- [Changes](CHANGELOG.md), [security](SECURITY.md), [conduct](CODE_OF_CONDUCT.md)

Planned next: folders to leave out, and a small search field that opens with a hotkey.

MIT licensed, see [LICENSE](LICENSE). `stem.blood` has code from the Blood project, see [THIRD-PARTY.md](THIRD-PARTY.md).
