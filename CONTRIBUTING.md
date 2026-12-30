# Contributing

Thank you for helping. Bug reports are as welcome as code, above all about files that aren't read properly and about Windows.

## Reporting a bug

[Open an issue](https://github.com/sergeakeen/bloodscent/issues/new/choose) with what you did, what you expected and what happened, your system, and the output of `bloodscent --version`. If a document isn't found or read, `bloodscent status --failed` may say why.

**Issues are public. Don't attach private documents, your index, or output with file names you want to keep to yourself.** A small made-up file that shows the same fault is best. For security problems see [SECURITY.md](SECURITY.md).

## What fits

- Documents are only ever read, never changed.
- No network access, and no dependency that needs it.
- One bad file must not stop or slow down the rest.
- Small and plain beats clever and configurable.

Please open an issue before you start on something large, such as a new file format or a change to the index, so that no work is wasted.

## Building

You need [Blood](https://github.com/anomalyco/blood) 0.0.26 and Clang 16 or newer. If Clang isn't the default compiler, name it with `BLOOD_CC`.

```sh
blood build bloodscent.main -o bloodscent
blood test bloodscent
blood test --engine vm bloodscent.window
blood lint                                  # a few known warnings remain
```

`./build-windows.sh` makes the Windows programs on Linux and also needs Zig 0.17 (`ZIG=/path/to/zig`) and Python 3. Don't run other `blood` commands meanwhile: both use the same store, and the build stops.

## The source

| Files | What they do |
|---|---|
| `main`, `output`, `serve` | commands, JSON output, MCP server |
| `engine`, `window/` | the window's engine, and the window |
| `index`, `keep`, `paths` | folders, the database, changes |
| `reader`, `extract`, `pdf_*`, `docx`, `office`, `mail` | from files to text |
| `passages`, `query`, `search`, `grep` | passages, typed searches, answers |
| `words`, `merge`, `lookup`, `stem` | the word file and searching it |

[docs/how-it-works.md](docs/how-it-works.md) explains how they fit together.

## Testing

The unit tests take seconds. Larger tests use the finished program and are Python scripts without dependencies. They need a work folder, about 2 GB:

```sh
export BLOODSCENT_DEV=/some/work/folder
python3 dev/corpus.py                       # once: about 10,000 test files
./bloodscent index $BLOODSCENT_DEV/corpus --db $BLOODSCENT_DEV/acc.db

python3 dev/accept.py                       # finds the planted answers
python3 dev/agent.py                        # file formats, JSON, MCP
python3 dev/watch.py                        # picking up changes
python3 dev/life.py                         # a killed reader, updates, deleted files
python3 dev/engine.py                       # the window's engine
python3 dev/words.py small                  # word file against full-text table;
python3 dev/words.py large                  #   two halves
python3 dev/pieces.py                       # the large word file, killed while it is made; needs acc.db
```

Run those that touch what you changed. On Windows, `bench/windows.ps1` tries the programs with made-up files.

If you fix a bug, add a test that fails without the fix. If you change searching, `dev/words.py` must still find no difference.

**Speed.** Say how you measured, on what, and that the computer was otherwise idle. `bench/` compares with other engines. Claims in the README must be reproducible.

## Pull requests

- One change per pull request, with a sentence on why.
- Follow the style around you: short names, comments that say why, plain words.
- Update the README and `CHANGELOG.md` if users will notice.
- Code from elsewhere needs a compatible license and an entry in `THIRD-PARTY.md`.

Contributions are under the [MIT license](LICENSE) of the project. Work made with AI tools is fine; you are responsible for it, so read and test it first.
