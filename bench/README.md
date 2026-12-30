# Benchmarks

```sh
bench/run.sh                 # the public test files: the Linux 6.12 documentation, 10,121 files
bench/run.sh ~/Documents     # or your own
```

Needs Blood, Clang and `./bloodscent` as in the main README, and Rust and Python 3.10. Use a computer that does nothing else: `bench.py` refuses to take times on a busy one.

## What is compared

bloodscent's search engine as its window uses it, [Tantivy](https://github.com/quickwit-oss/tantivy) 0.27 and SQLite FTS5, each inside one process with its index open. The time runs from the query's text to the 10 best files and the number of all matching files. It doesn't include showing them.

- **The same text.** All three index the text that bloodscent took out of the files, with the file's name.
- **The same queries**, 60 of each kind, chosen from the text by a fixed random number. Kinds are reported apart, never as one average.
- **The same clock.** The first time a query is asked, and the best of six. Three rounds, the median counts.
- **The others in good shape.** One segment for Tantivy, `optimize` for FTS5, release builds.

## What isn't the same

- bloodscent works out the best files for common words when it makes the index, so a single common word is mostly looked up. The others calculate.
- bloodscent ranks by passages, the others by whole files, so the order of results differs. The number of files must be the same as in FTS5; `bench.py` fails if it isn't.
- Half-typed words are not yet a fair comparison: FTS5 runs without its optional prefix index, and Tantivy runs a regular expression and doesn't rank.
- bloodscent answers phrases from SQLite, not from its word index, and misses those that run over the border between two passages.
- Tantivy's word endings (Snowball) differ a little from the others' (Porter).
- bloodscent's time for building includes finding and reading the files.

## Correctness

`bench.py check SEED` indexes 500 files, edits, deletes, renames and adds files at random four times, and compares the files found for 75 searches each time with an FTS5 index made afresh from the original files. Meanwhile another program searches all the time, and no search may fail.

`windows.ps1` tries the programs on a real Windows PC with made-up files, `windows-real.ps1` with a copy of your own index and of some documents. How to start them is written at their top.
