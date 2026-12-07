use clap::{Parser, Subcommand};
use serde::Deserialize;
use std::{fs, path::PathBuf, process::ExitCode};

#[derive(Parser)]
#[command(name = "osint-core", version, about = "Rust search core for AOC")]
struct Cli {
    #[command(subcommand)]
    command: Commands,
}

#[derive(Subcommand)]
enum Commands {
    Search {
        #[arg(long)]
        catalog: PathBuf,
        #[arg(long)]
        query: String,
    },
}

#[derive(Deserialize)]
struct Catalog {
    entries: Vec<Entry>,
}

#[derive(Deserialize)]
struct Entry {
    id: String,
    name: String,
    category: String,
    description: String,
    url: String,
    scope: String,
}

fn main() -> ExitCode {
    match Cli::parse().command {
        Commands::Search { catalog, query } => search(catalog, query),
    }
}

fn search(path: PathBuf, query: String) -> ExitCode {
    let raw = match fs::read_to_string(path) {
        Ok(value) => value,
        Err(err) => {
            eprintln!("cannot read catalog: {err}");
            return ExitCode::from(2);
        }
    };

    let data: Catalog = match serde_json::from_str(&raw) {
        Ok(value) => value,
        Err(err) => {
            eprintln!("invalid catalog JSON: {err}");
            return ExitCode::from(2);
        }
    };

    let needle = query.to_lowercase();
    let mut count = 0usize;

    for entry in data.entries {
        let haystack = format!(
            "{} {} {} {}",
            entry.name, entry.category, entry.description, entry.id
        )
        .to_lowercase();

        if haystack.contains(&needle) {
            println!(
                "{}\t{}\t{}\t{}\t{}",
                entry.id, entry.name, entry.category, entry.url, entry.scope
            );
            count += 1;
        }
    }

    if count == 0 {
        println!("No catalog entries matched: {query}");
    }

    ExitCode::SUCCESS
}
