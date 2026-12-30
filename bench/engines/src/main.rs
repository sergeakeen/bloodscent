//! Tantivy and SQLite FTS5 on the same documents and queries as bloodscent.
//!   engines build tantivy|fts5 DOCS.jsonl DIR
//!   engines query tantivy|fts5 DIR QUERIES.txt     one line per query: query, files, then the first
//!     time and the best of six in ns for the 10 best files, the same with a count, and the 10 files.
//!     With a count is asked first, so only its first time is a true one.
//! A document is one row: file name and text. Both engines run in this process, on one thread.
use rusqlite::Connection;
use std::{fs, hint::black_box, io::{BufRead, BufReader}, path::Path, time::Instant};
use tantivy::collector::{Count, TopDocs};
use tantivy::query::{BooleanQuery, Occur, PhraseQuery, Query, RegexQuery, TermQuery};
use tantivy::schema::{IndexRecordOption, Schema, TextFieldIndexing, TextOptions, FAST, STORED};
use tantivy::tokenizer::{AsciiFoldingFilter, Language, LowerCaser, SimpleTokenizer, Stemmer, TextAnalyzer};
use tantivy::{doc, Index, IndexWriter, Term};

type Res<T> = Result<T, Box<dyn std::error::Error>>;

fn docs(path: &str) -> Res<impl Iterator<Item = (u64, String)>> {
    Ok(BufReader::new(fs::File::open(path)?).lines().map(|l| {
        let v: serde_json::Value = serde_json::from_str(&l.unwrap()).unwrap();
        (v["id"].as_u64().unwrap(), format!("{}\n{}", v["name"].as_str().unwrap(), v["body"].as_str().unwrap()))
    }))
}

fn analyzer() -> TextAnalyzer {
    TextAnalyzer::builder(SimpleTokenizer::default()).filter(LowerCaser).filter(AsciiFoldingFilter).filter(Stemmer::new(Language::English)).build()
}

fn build(engine: &str, from: &str, dir: &str) -> Res<()> {
    fs::create_dir_all(dir)?;
    if engine == "tantivy" {
        let mut s = Schema::builder();
        let text = TextFieldIndexing::default().set_tokenizer("words").set_index_option(IndexRecordOption::WithFreqsAndPositions);
        let text = s.add_text_field("text", TextOptions::default().set_indexing_options(text).set_stored());
        let id = s.add_u64_field("id", FAST | STORED);
        let index = Index::create_in_dir(dir, s.build())?;
        index.tokenizers().register("words", analyzer());
        let mut w: IndexWriter = index.writer_with_num_threads(1, 200_000_000)?;
        for (n, t) in docs(from)? { w.add_document(doc!(id => n, text => t))?; }
        w.commit()?;
        // One segment is the fastest to search.
        let all = index.searchable_segment_ids()?;
        if all.len() > 1 { w.merge(&all).wait()?; }
        w.garbage_collect_files().wait()?;
        w.wait_merging_threads()?;
    } else {
        let db = Connection::open(Path::new(dir).join("fts5.db"))?;
        // bloodscent's own full-text table has the same tokenizer.
        db.execute_batch("PRAGMA journal_mode=WAL; CREATE VIRTUAL TABLE t USING fts5(x, tokenize='porter unicode61 remove_diacritics 2'); BEGIN")?;
        { let mut p = db.prepare("INSERT INTO t(rowid, x) VALUES (?1, ?2)")?; for (n, t) in docs(from)? { p.execute((n as i64, t))?; } }
        db.execute_batch("COMMIT; INSERT INTO t(t) VALUES ('optimize'); PRAGMA wal_checkpoint(TRUNCATE); VACUUM")?;
    }
    Ok(())
}

/// First time and best of six, in ns.
fn time<T>(mut f: impl FnMut() -> Res<T>) -> Res<(T, u128, u128)> {
    let t = Instant::now();
    let mut out = f()?;
    let first = t.elapsed().as_nanos();
    let mut best = first;
    for _ in 0..5 { let t = Instant::now(); out = black_box(f()?); best = best.min(t.elapsed().as_nanos()); }
    Ok((out, first, best))
}

/// `"one" "two"`, `"a phrase"` and `beg*`, as bloodscent and FTS5 read them.
fn parse(q: &str, field: tantivy::schema::Field) -> Res<Box<dyn Query>> {
    let mut all: Vec<(Occur, Box<dyn Query>)> = vec![];
    for (i, part) in q.split('"').enumerate() {
        for piece in if i % 2 == 1 { vec![part] } else { part.split_whitespace().collect() } {
            if let Some(p) = piece.strip_suffix('*') { all.push((Occur::Must, Box::new(RegexQuery::from_pattern(&format!("{p}.*"), field)?))); continue; }
            let (mut a, mut words) = (analyzer(), vec![]);
            a.token_stream(piece).process(&mut |t| words.push(Term::from_field_text(field, &t.text)));
            all.push((Occur::Must, if words.len() == 1 { Box::new(TermQuery::new(words.remove(0), IndexRecordOption::WithFreqs)) } else { Box::new(PhraseQuery::new(words)) }));
        }
    }
    Ok(if all.len() == 1 { all.remove(0).1 } else { Box::new(BooleanQuery::new(all)) })
}

fn say(q: &str, n: usize, top: (u128, u128), count: (u128, u128), ids: &[u64]) {
    println!("{q}\t{n}\t{}\t{}\t{}\t{}\t{}", top.0, top.1, count.0, count.1, ids.iter().map(|x| x.to_string()).collect::<Vec<_>>().join(","));
}

fn query(engine: &str, dir: &str, file: &str) -> Res<()> {
    let queries: Vec<String> = fs::read_to_string(file)?.lines().map(|l| l.split('\t').next().unwrap().to_string()).filter(|l| !l.is_empty()).collect();
    if engine == "tantivy" {
        let index = Index::open_in_dir(dir)?;
        index.tokenizers().register("words", analyzer());
        let field = index.schema().get_field("text")?;
        let searcher = index.reader()?.searcher();
        let columns: Vec<_> = searcher.segment_readers().iter().map(|r| r.fast_fields().u64("id").unwrap()).collect();
        let ids = |hits: Vec<(f32, tantivy::DocAddress)>| hits.iter().map(|(_, a)| columns[a.segment_ord as usize].first(a.doc_id).unwrap()).collect::<Vec<u64>>();
        // Like the other two, warm up with one search.
        searcher.search(&*parse("\"the\"", field)?, &Count)?;
        for q in &queries {
            let ((found, n), c, d) = time(|| { let (h, n) = searcher.search(&*parse(q, field)?, &(TopDocs::with_limit(10).order_by_score(), Count))?; Ok((ids(h), n)) })?;
            let (_, a, b) = time(|| Ok(ids(searcher.search(&*parse(q, field)?, &TopDocs::with_limit(10).order_by_score())?)))?;
            say(q, n, (a, b), (c, d), &found);
        }
    } else {
        let db = Connection::open(Path::new(dir).join("fts5.db"))?;
        db.execute_batch("PRAGMA mmap_size=4000000000; PRAGMA cache_size=-65536")?;
        let mut best = db.prepare("SELECT rowid FROM t WHERE t MATCH ?1 ORDER BY rank LIMIT 10")?;
        let mut count = db.prepare("SELECT count(*) FROM t WHERE t MATCH ?1")?;
        let _: i64 = count.query_row(["\"the\""], |r| r.get(0))?;
        for q in &queries {
            let ((found, n), c, d) = time(|| {
                let v = best.query_map([q], |r| r.get::<_, i64>(0))?.collect::<Result<Vec<_>, _>>()?;
                Ok((v, count.query_row([q], |r| r.get::<_, i64>(0))?))
            })?;
            let (_, a, b) = time(|| Ok(best.query_map([q], |r| r.get::<_, i64>(0))?.collect::<Result<Vec<_>, _>>()?))?;
            say(q, n as usize, (a, b), (c, d), &found.iter().map(|x| *x as u64).collect::<Vec<_>>());
        }
    }
    let status = fs::read_to_string("/proc/self/status").unwrap_or_default();
    for l in status.lines().filter(|l| l.starts_with("VmHWM") || l.starts_with("RssAnon")) { println!("{l}"); }
    Ok(())
}

fn main() -> Res<()> {
    let a: Vec<String> = std::env::args().collect();
    let a: Vec<&str> = a.iter().map(|s| s.as_str()).collect();
    match a[1..] {
        ["build", e, from, dir] => build(e, from, dir),
        ["query", e, dir, file] => query(e, dir, file),
        _ => Err("see the top of src/main.rs".into()),
    }
}
