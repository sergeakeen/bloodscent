#!/usr/bin/env python3
"""bloodscent against Tantivy and SQLite FTS5, and its answers against an independent index.

  bench.py quiet            is the computer quiet enough?
  bench.py prepare FOLDER   index FOLDER, give both other engines the same text, choose queries
  bench.py speed            time all three, three rounds, results in WORK/results.md
  bench.py update           one changed file in the large index, 30 times
  bench.py check [SEED]     random files and random edits: the same files as FTS5 made from the originals?

WORK is $BENCH_WORK, else ~/.cache/bloodscent-bench/work. `speed` and `update` refuse to run on a busy
computer; --busy runs them anyway and marks the result. How it is measured: see README.md here.
"""
import glob, json, os, random, re, shutil, sqlite3, statistics as st, subprocess, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
CACHE = os.path.expanduser('~/.cache/bloodscent-bench'); W = os.environ.get('BENCH_WORK', CACHE + '/work')
X = os.environ.get('BLOODSCENT', ROOT + '/bloodscent'); DB = W + '/i.db'
ENGINE = W + '/window-engine'; OTHERS = os.environ.get('CARGO_TARGET_DIR', CACHE + '/target') + '/release/engines'
ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]; BUSY = '--busy' in sys.argv
TOKENIZE = "tokenize='porter unicode61 remove_diacritics 2'"
CLASSES = ['one word, common', 'one word, rare', 'two words', 'three or four words', 'half-typed word', 'phrase']


def run(*a, ok=(0,), **k):
    r = subprocess.run(a, capture_output=True, text=True, **k)
    if r.returncode not in ok: sys.exit(f'{a[:3]} failed with {r.returncode}: {r.stdout[-500:]} {r.stderr[-1500:]}')
    return r


def load():
    """Share of all processors that is in use, over three seconds."""
    def read(): v = [int(x) for x in open('/proc/stat').readline().split()[1:]]; return sum(v), v[3] + v[4]
    a = read(); time.sleep(3); b = read(); return 1 - (b[1] - a[1]) / (b[0] - a[0])


def quiet():
    used = load(); print(f'processors in use: {used:.0%}')
    if used > .05 and not BUSY: sys.exit('The computer is busy, so times would be wrong. Try later, or add --busy.')
    return used


def size(path): return sum(os.path.getsize(f) for f in glob.glob(path + '*') if os.path.isfile(f)) if not os.path.isdir(path) else sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(path) for f in fs)


def choose(docs, per=60):
    """Queries from the text itself, the same for everyone who has the same files."""
    r = random.Random(1); word = re.compile(r'[^\W_]+'); plain = re.compile(r'[a-z]{3,14}$')
    sample = r.sample(docs, min(2000, len(docs))); has = {}
    for d in sample:
        for w in set(word.findall(d['body'].lower())): has[w] = has.get(w, 0) + 1
    # bloodscent leaves out words such as `and*` when there are others.
    skip = re.search(r'const COMMON: str = "(.*)"', open(ROOT + '/query.blood').read())[1].split()
    good = [w for w in sorted(has) if plain.match(w)]
    common = [w for w in good if has[w] > len(sample) * .1]; rare = [w for w in good if has[w] <= 3]
    out = {c: [] for c in CLASSES}; tries = 0
    few = lambda: sys.exit('These files have too little English text to choose queries from. bench/fetch.sh gets files that do.')
    if not common or not rare: few()
    def again():
        nonlocal tries; tries += 1
        if tries > 100_000: few()
    out[CLASSES[0]] = [f'"{w}"' for w in r.sample(common, min(per, len(common)))]
    out[CLASSES[1]] = [f'"{w}"' for w in r.sample(rare, min(per, len(rare)))]
    def near(n):
        while True:
            again()
            b = r.choice(sample)['body']; at = r.randrange(max(1, len(b) - 800)); w = [x for x in word.findall(b[at:at + 800].lower())[1:-1]]
            if len(w) > 20: return w
    def some(n):
        while True:
            again(); w = list(dict.fromkeys(x for x in near(n) if plain.match(x) and x in has))
            if len(w) >= n: return r.sample(w, n)
    for _ in range(per):
        out[CLASSES[2]].append(' '.join(f'"{w}"' for w in some(2))); out[CLASSES[3]].append(' '.join(f'"{w}"' for w in some(r.choice([3, 4]))))
        a, b = some(2)
        while b[:3] in skip: a, b = some(2)
        out[CLASSES[4]].append(r.choice([f'{b[:3]}*', f'"{a}" {b[:3]}*']))
        while True:
            w = near(3); i = r.randrange(len(w) - 3); p = w[i:i + r.choice([2, 3])]
            if all(plain.match(x) for x in p): break
        out[CLASSES[5]].append('"' + ' '.join(p) + '"')
    return out


def prepare(folder):
    shutil.rmtree(W, ignore_errors=True) if os.path.exists(W + '/made-by-bench') else None
    os.makedirs(W, exist_ok=True); open(W + '/made-by-bench', 'w').close()
    jobs = [subprocess.Popen(['cargo', 'build', '--release', '--locked'], cwd=HERE + '/engines', env={**os.environ, 'CARGO_TARGET_DIR': os.path.dirname(os.path.dirname(OTHERS))}),
            subprocess.Popen(['blood', 'build', 'bloodscent.engine.main', '-o', ENGINE], cwd=ROOT)]
    if any([j.wait() for j in jobs]): sys.exit('building failed')
    facts = {'folder': os.path.abspath(folder)}
    t = time.time(); run(X, 'index', folder, '--db', DB); facts['bloodscent build s'] = time.time() - t
    c = sqlite3.connect(DB); names = dict(c.execute('SELECT id, path FROM docs')); docs = []
    for row, name, body in c.execute('SELECT id, c0, c1 FROM words_content ORDER BY id'):
        if not docs or docs[-1]['id'] != row >> 16: docs.append({'id': row >> 16, 'name': '', 'body': []})
        docs[-1]['name'] += name or ''; docs[-1]['body'].append(body or '')
    for d in docs: d['body'] = ''.join(d['body'])
    with open(W + '/docs.jsonl', 'w') as f: f.writelines(json.dumps(d) + '\n' for d in docs)
    q = choose(docs); json.dump(q, open(W + '/queries.json', 'w'), indent=1)
    with open(W + '/queries.txt', 'w') as f: f.writelines(x + '\n' for c in CLASSES for x in q[c])
    # One after the other, so that the build times mean something.
    for e in ('tantivy', 'fts5'):
        t = time.time(); run(OTHERS, 'build', e, W + '/docs.jsonl', f'{W}/{e}'); facts[e + ' build s'] = time.time() - t
    facts.update({'files': len(names), 'text MB': sum(len(d['body'].encode()) for d in docs) / 1e6, 'bloodscent MB': size(DB) / 1e6, 'tantivy MB': size(W + '/tantivy') / 1e6, 'fts5 MB': size(W + '/fts5') / 1e6})
    json.dump(facts, open(W + '/facts.json', 'w'), indent=1); print(json.dumps(facts, indent=1))


def ours():
    r = run(ENGINE, DB, X, 'find:"the"', 'limit:10', 'queries:' + W + '/queries.txt', 'memory', timeout=600)
    # Times come in whole microseconds.
    rows = {p[1]: (int(p[2]), int(p[3]) * 1000, int(p[4]) * 1000) for p in (l.split('\t') for l in r.stdout.splitlines()) if p[0] == 'q'}
    return rows, r.stdout


def theirs(e):
    r = run(OTHERS, 'query', e, f'{W}/{e}', W + '/queries.txt', timeout=900)
    return {p[0]: (int(p[1]), *[int(x) for x in p[2:6]]) for p in (l.split('\t') for l in r.stdout.splitlines()) if len(p) == 7}, r.stdout


def speed():
    used = quiet(); q = json.load(open(W + '/queries.json')); facts = json.load(open(W + '/facts.json')); rounds = []; mem = {}
    # The window's engine also watches the folders; without any it only searches, like the other two.
    c = sqlite3.connect(DB); roots = c.execute('SELECT path FROM roots').fetchall(); c.execute('DELETE FROM roots'); c.commit(); c.close()
    try:
        for n in range(3):
            b, o1 = ours(); t, o2 = theirs('tantivy'); f, o3 = theirs('fts5'); rounds.append((b, t, f))
            for name, o in (('bloodscent', o1), ('tantivy', o2), ('fts5', o3)): mem[name] = max(mem.get(name, 0), int(re.search(r'VmHWM:\s*(\d+)', o)[1]) / 1024)
    finally:
        c = sqlite3.connect(DB); c.executemany('INSERT OR IGNORE INTO roots(path) VALUES (?)', roots); c.commit(); c.close()
    # Every query must have been answered by all of them, with as many files. A phrase over the border
    # between two of bloodscent's passages is not found there; other differences are faults.
    b, t, f = rounds[0]; wrong = [(x, b.get(x, ('none',))[0], f[x][0]) for c in CLASSES for x in q[c] if x not in b or (b[x][0] != f[x][0] if c != 'phrase' else b[x][0] > f[x][0])]
    out = [f'{facts["files"]} files, {facts["text MB"]:.0f} MB of text. ' + ('**Measured on a busy computer, not for publishing.** ' if used > .05 else '') + f'{os.cpu_count()} processors, ' + re.search(r'model name\s*:\s*(.*)', open('/proc/cpuinfo').read())[1], '']
    cell = lambda v: f'{v / 1e6:.2f} ms' if v >= 1e6 else f'{v / 1000:.1f} µs'
    def table(title, heads, pick):
        out.extend([f'**{title}** (median / 90% under / worst): the 10 best files and how many there are', '', '| Query | ' + ' | '.join(heads) + ' |', '|---|' + '---:|' * len(heads)])
        for c in CLASSES:
            row = []
            for eng, col in pick:
                v = sorted(st.median(r[eng][x][col] for r in rounds) for x in q[c] if x in rounds[0][eng]); row.append(f'{cell(st.median(v))} / {cell(v[int(len(v) * .9)])} / {cell(v[-1])}')
            out.append(f'| {c} ({len(q[c])}) | ' + ' | '.join(row) + ' |')
        out.append('')
    table('First time a query is asked', ['bloodscent', 'Tantivy', 'FTS5'], [(0, 1), (1, 3), (2, 3)])
    table('Best of six', ['bloodscent', 'Tantivy', 'Tantivy without the count', 'FTS5', 'FTS5 without the count'], [(0, 2), (1, 4), (1, 2), (2, 4), (2, 2)])
    out.extend(['| | bloodscent | Tantivy | FTS5 |', '|---|---:|---:|---:|'] + [f'| {n} | ' + ' | '.join(f'{v:.0f} {u}' for v in vs) + ' |' for n, u, vs in (
        ('Index with text', 'MB', [facts[e + ' MB'] for e in ('bloodscent', 'tantivy', 'fts5')]), ('Memory at most, mapped files included', 'MB', [mem[e] for e in ('bloodscent', 'tantivy', 'fts5')]),
        ('Building, bloodscent also reads the files', 's', [facts[e + ' build s'] for e in ('bloodscent', 'tantivy', 'fts5')]))])
    out.append(f'\nFiles found: {len(wrong)} queries differ from FTS5' + (': ' + '; '.join(f'`{x}` {a} against {b}' for x, a, b in wrong[:10]) if wrong else '.'))
    lost = [x for x in q['phrase'] if b[x][0] < f[x][0]]; out.append(f'Phrases for which bloodscent finds fewer files, because they run over a passage border: {len(lost)} of {len(q["phrase"])}.')
    open(W + '/results.md', 'w').write('\n'.join(out) + '\n'); print('\n'.join(out)); json.dump(rounds, open(W + '/rounds.json', 'w'))
    sys.exit(len(wrong) > 0)


def update():
    used = quiet(); D = W + '/one'; B = W + '/one.db'; shutil.rmtree(D, ignore_errors=True); os.makedirs(D); [os.remove(f) for f in glob.glob(B + '*')]
    for f in glob.glob(DB + '*'): shutil.copy(f, B + f[len(DB):])
    for i in range(20): open(f'{D}/{i}.txt', 'w').write(f'marmalade {i}\n')
    go = lambda: run(X, 'index', D, '--db', B); go(); t = []; idle = []
    for i in range(30):
        open(D + '/9.txt', 'w').write(f'periwinkle{i} ' * (i + 1)); a = time.time(); go(); t.append((time.time() - a) * 1000)
        r = json.loads(run(X, 'search', f'periwinkle{i}', '--json', '--db', B).stdout)
        if r['files_found'] != 1: sys.exit(f'FAIL: change {i} is not found')
    for i in range(10): a = time.time(); go(); idle.append((time.time() - a) * 1000)
    t.sort(); [os.remove(f) for f in glob.glob(B + '*')]
    print(f'one changed file, whole command: median {st.median(t):.0f} ms, 90% under {t[26]:.0f}, worst {t[-1]:.0f} (limit 100); nothing changed: {st.median(idle):.0f} ms' + (', BUSY COMPUTER' if used > .05 else ''))
    sys.exit(st.median(t) >= 100)


def check(seed):
    """Reads the original files itself, so it also checks reading and updating, not just searching."""
    r = random.Random(seed); D = f'{W}/check-{seed}'; B = D + '/i.db'; F = D + '/docs'; shutil.rmtree(D, ignore_errors=True); os.makedirs(F); bad = 0; phrases = short = 0
    folder = json.load(open(W + '/facts.json'))['folder']; pool = []
    every = sorted(os.path.join(d, f) for d, _, fs in os.walk(folder) for f in fs if f.endswith(('.txt', '.md', '.rst', '.py', '.yaml', '.c', '.h'))); r.shuffle(every)
    for p in every:
        try: s = open(p, encoding='utf-8', newline='').read()
        except (UnicodeDecodeError, OSError): continue
        # bloodscent cuts text without spaces after 4,000 characters, so leave such files out,
        # and those with the word that only the anchor may have.
        if 0 < len(s) < 100_000 and not re.search(r'[\x00-\x08\x0b-\x1f\x7f\ufeff]', s.replace('\r\n', '\n')) and max(map(len, s.split()), default=0) < 1500 and 'heliotrope' not in s.lower(): pool.append((os.path.basename(p), s))
        if len(pool) == 700: break
    write = lambda n, s: open(f'{F}/{n}', 'w', encoding='utf-8', newline='').write(s)
    for i, (n, s) in enumerate(pool[:500]): write(f'{i}_{n}', s)
    write('anchor.txt', 'the unchanging heliotrope'); spare = pool[500:]; stop = threading.Event(); asked = []; lost = []
    def ask(q): x = run(X, 'search', q, '--json', '--limit', '1000', '--db', B, ok=(0, 1)); return json.loads(x.stdout)
    def meanwhile():
        while not stop.is_set():
            x = subprocess.run([X, 'search', 'heliotrope', '--json', '--db', B], capture_output=True, text=True); asked.append(1)
            if x.returncode or json.loads(x.stdout)['files_found'] != 1: lost.append((x.returncode, x.stdout[:200], x.stderr[:200]))
            time.sleep(.02)
    def edit(k):
        fs = [f for f in sorted(os.listdir(F)) if f != 'anchor.txt']; r.shuffle(fs)
        for f in fs[:k]: s = open(f'{F}/{f}', encoding='utf-8', newline='').read(); a = r.randrange(len(s) + 1); write(f, s[:a] + ' tangerine contract ' + s[r.randrange(a, len(s) + 1):])
        for f in fs[k:k + k // 2]: os.remove(f'{F}/{f}')
        for f in fs[k * 2:k * 2 + k // 2]: os.rename(f'{F}/{f}', f'{F}/moved_{f}')
        for i in range(k // 2):
            if spare: n, s = spare.pop(); write(f'new{k}_{n}', s)
    def compare(name):
        nonlocal bad, phrases, short
        c = sqlite3.connect(':memory:'); c.execute(f'CREATE VIRTUAL TABLE t USING fts5(name, body, {TOKENIZE})'); docs = []
        for f in sorted(os.listdir(F)): docs.append((f, open(f'{F}/{f}', encoding='utf-8', newline='').read()))
        c.executemany('INSERT INTO t VALUES (?, ?)', docs); diff = []; n = 0; qs = [x for y in choose([{'body': d[1]} for d in docs if len(d[1]) > 1000], 12).values() for x in y] + ['"tangerine"', '"tangerine" "contract"', 'mov*']
        for q in qs:
            want = {x for x, in c.execute('SELECT name FROM t WHERE t MATCH ?', (q,))}; a = ask(q); got = {os.path.basename(x['path']) for x in a['results']} if a['complete'] else set(); n += 1
            if re.fullmatch(r'"[^"]* [^"]*"', q): phrases += 1; short += got < want; same = got <= want
            else: same = got == want and (not want or a['files_found'] == len(want))
            if not same: diff.append((q, 'missing', sorted(want - got)[:3], 'too many', sorted(got - want)[:3]))
        bad += len(diff); print('ok  ' if not diff else 'FAIL', f'seed {seed}, {name}: {n} searches in {len(docs)} files, {len(diff)} differ', *diff[:5], flush=True)
    run(X, 'index', F, '--db', B); compare('new index'); t = threading.Thread(target=meanwhile); t.start()
    try:
        for k in (1, 10, 40, 150): edit(k); run(X, 'update', '--db', B); compare(f'after {k * 2 + k // 2} edits')
    finally: stop.set(); t.join()
    bad += len(lost); print('ok  ' if not lost else 'FAIL', f'seed {seed}, searches during updates: {len(asked)}, {len(lost)} failed', *lost[:3]); print(f'     phrases: {phrases}, fewer files for {short} (passage borders)')
    if not bad: shutil.rmtree(D)
    sys.exit(bad > 0)


if __name__ == '__main__':
    match ARGS:
        case ['prepare', folder]: prepare(folder)
        case ['quiet']: quiet()
        case ['speed']: speed()
        case ['update']: update()
        case ['check', *s]: check(int(s[0]) if s else 1)
        case _: sys.exit(__doc__)
