# How bloodscent works

## Reading files

`index.blood` walks the folders and compares size and date with what it knows. New and changed files go to worker processes (`reader.blood`): copies of the program that read up to 24 files each and send back plain text. If one crashes or takes longer than a minute, only the file it was reading is marked and skipped.

`extract.blood` chooses the reader for each kind: PDF (`pdf_text.blood`, `pdf_fonts.blood`), Word (`docx.blood`), Excel and PowerPoint (`office.blood`), email (`mail.blood`), and everything else as text.

`passages.blood` cuts the text into passages of about 350 tokens, at pages, headings and paragraphs where it can. Search works on passages, which is why it can point to a page or line.

## Two indexes

**The database**, `index.db`, is SQLite, read and written by Blood's own `bsqlite`. It has the text, where each passage is, and an FTS5 full-text table. It is the truth: everything else can be made again from it.

**The word file**, `index.db.words-…`, is what makes searches fast. The engine maps it into memory and usually answers without touching the database (`words.blood` makes it, `lookup.blood` reads it).

- Words are in order, so a word is found by binary search, and all words with the same beginning are neighbours. That is what makes half-typed words quick.
- For each word there is a list of the passages that have it. Only the distance to the previous passage is stored, in as few bytes as it needs, with one bit for "once in this passage", the usual case.
- A word in more than 512 passages also stores, in one byte per document, the most that document can score. It is rounded up, never down.
- Where each word is in its passages comes last in the file, apart from the lists, so that only phrases read it.
- The best 200 files of a common word are worked out in advance. So are the lists of word beginnings with more than 12,000 passages, such as `co`.

## Searching

`query.blood` takes the typed text apart. A search then:

1. collects the documents that have the words,
2. keeps the best results so far, and skips every document whose highest possible score can't beat them,
3. scores the rest exactly.

Each word is scored per passage with BM25; a word in the file's name counts eight times. A file gets the best passage for each word, plus its best single passage, where several of the words together count extra. If no file has every word, the files with the most telling ones are shown.

A phrase, or a term such as `don't` that is several words, starts from its rarest word: every place of that word is a place where the phrase may be, and each further word leaves only those where it stands in the right position. What is left is scored like the list of a single word. A phrase is found within a passage, not over the border between two.

## Keeping up with changes

Triggers in the database write down every changed document, so no program can forget to, not even an older version of bloodscent. A second, small word file covers up to 2,000 changed passages, or 1% of all. With more changes, the large file is made anew.

For that, no text is read twice. New text goes into pieces of about 48 MB of text each, small word files on the disk. Then `merge.blood` puts the old large file and the pieces together, word by word, and writes the new one straight to the disk. So it takes about the same memory for any number of documents, and when the program is closed meanwhile, the finished pieces are used the next time. Each piece has in its name the last change it knows; documents that changed later are left out of it and read again. `dev/pieces.py` tests that.

A search uses the word files only if they match the database exactly. If they don't, it uses the full-text table: the same files in the same order, just later. `dev/words.py` tests that.

The window compares the folders again and again. After each check it waits 20 times as long as the check took, from 3 seconds to 5 minutes, so that a large drive isn't read all the time.

A folder that is taken out goes in two steps. First it leaves the list, together with a note that something has to be removed; then its files go in small groups. So the window can be closed in between, and the next check goes on.

On Windows, whoever writes to the database locks out everyone else. So it is open for writing only for short moments, never while files are read.

## Safety

- Nothing writes to your documents.
- `package.blood` lists what the program may do. Network access isn't on the list, so the compiler refuses it, also in dependencies. The C part of Blood's window library is outside this check.
- Control characters are taken out of excerpts, so a document can't send commands to your terminal.

## What it costs

| | 10,000 files, 180 MB of text | 65,000 files on a Windows PC |
|---|---:|---:|
| Index | 413 MB | 1.6 GB, before the large word file |
| Memory of the window, in use | not measured | 150 to 210 MB |
| Memory while the large word file is made | 75 MB | not measured since it is made in pieces; 800 MB with 0.6.0 |
| Checking the folders for changes | 0.06 s | about 12 s |
