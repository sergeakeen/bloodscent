# Security

bloodscent reads files that may come from anyone and keeps a copy of their text, so faults here matter.

## Reporting

Please **don't open a public issue**. Use [Report a vulnerability](https://github.com/sergeakeen/bloodscent/security/advisories/new) on GitHub; only the maintainers see it. Say what happens and how to repeat it, if possible with a small made-up file. This is a small project without fixed response times, but such reports come first.

Only the newest version gets fixes.

## Of interest

- a document that makes bloodscent run code, write outside its index, or harm the terminal
- a document that stops the indexing of other files
- anything that makes network connections
- the MCP server answering from outside the folders it was limited to

## Known and intended

- **The index isn't encrypted** and contains the text of your documents. Anyone who can read it can read them. When a document is deleted, its text is taken out at the next check of the folder, but traces can stay in the file until it is overwritten. To be rid of all of it, delete the index files.
- An AI agent that uses bloodscent sends what it reads to its own provider. One that can run commands can also read your files without bloodscent.
- The network guarantee comes from Blood's compiler and doesn't cover the C part of the window library.
