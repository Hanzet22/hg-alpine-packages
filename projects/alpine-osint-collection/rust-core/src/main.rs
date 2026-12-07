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
    if query.trim().is_empty() {
        eprintln!("query must not be empty");
        return ExitCode::from(2);
    }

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

    let matches = matching_entries(&data, &query);
    if matches.is_empty() {
        println!("No catalog entries matched: {query}");
        return ExitCode::SUCCESS;
    }

    for entry in matches {
        println!(
            "{}\t{}\t{}\t{}\t{}",
            entry.id, entry.name, entry.category, entry.url, entry.scope
        );
    }

    ExitCode::SUCCESS
}

fn matching_entries<'a>(catalog: &'a Catalog, needle: &str) -> Vec<&'a Entry> {
    let needle = needle.to_lowercase();
    catalog
        .entries
        .iter()
        .filter(|entry| {
            let haystack = format!(
                "{} {} {} {}",
                entry.name, entry.category, entry.description, entry.id
            )
            .to_lowercase();
            haystack.contains(&needle)
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sample_catalog() -> Catalog {
        Catalog {
            entries: vec![Entry {
                id: "internet-archive".into(),
                name: "Internet Archive".into(),
                category: "archives".into(),
                description: "Historical public webpages".into(),
                url: "https://web.archive.org/".into(),
                scope: "public-web-content".into(),
            }],
        }
    }

    #[test]
    fn search_is_case_insensitive() {
        let catalog = sample_catalog();
        assert_eq!(matching_entries(&catalog, "INTERNET").len(), 1);
    }

    #[test]
    fn search_matches_category_and_identifier() {
        let catalog = sample_catalog();
        assert_eq!(matching_entries(&catalog, "archives").len(), 1);
        assert_eq!(matching_entries(&catalog, "internet-archive").len(), 1);
    }

    #[test]
    fn search_returns_no_match_for_unknown_terms() {
        let catalog = sample_catalog();
        assert!(matching_entries(&catalog, "not-in-catalog").is_empty());
    }

    #[test]
    fn malformed_catalog_json_is_rejected() {
        assert!(serde_json::from_str::<Catalog>("{not-json").is_err());
    }
}
