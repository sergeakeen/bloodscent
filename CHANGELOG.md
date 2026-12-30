# Changes

## 0.7.0, 2026-12-30

- Phrases, and terms such as `don't`, are answered from the word file: 0.25 ms instead of 22 ms for 10,000 files. The word file is half as large again, and is made anew once after the update.
- The large word file is made in pieces: 75 MB of memory instead of 200 MB for 10,000 files, and closing the program no longer starts it over
- The window has settings: the folders, with a way to take one out, where the index is and how large, and whether fast search is ready
- Buttons for kinds of files in the window
- The program ends within a second when the window is closed. Before, it could work on for minutes and keep the index from being used
- Files that usually hold secrets, such as `prod.env` and `credentials.json`, are no longer read; those already in an index are taken out at the next check, though their text can stay inside the index file. To be rid of it, delete the index and index your folders again
- Taking a folder out of an index of over 1 GB left its text in the file, and on Windows an old word file could stay. Both are cleaned up now
- The window has no C code of its own any more

## 0.6.0, 2026-12-30

The first public version, as source code.

- Search in PDF, Word (`.docx`), Excel (`.xlsx`), PowerPoint (`.pptx`), email (`.eml`), web pages, Markdown, text and code, with the page, slide, sheet, heading or line
- A window for Windows that finds files as you type
- The commands `index`, `update`, `watch`, `search`, `grep`, `read`, `status` and `forget`, on Linux and Windows
- JSON output, an MCP server and a skill for AI agents
- A search index of its own beside SQLite's full-text table, for words and half-typed words

Known limits are in the [README](README.md#limits).
