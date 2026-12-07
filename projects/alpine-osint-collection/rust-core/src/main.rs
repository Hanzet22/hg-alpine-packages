use clap::{Parser, Subcommand};
use serde::{Deserialize, Serialize};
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
        #[arg(long)]
        category: Option<String>,
        #[arg(long, default_value_t = 50)]
        limit: usize,
        #[arg(long)]
        json: bool,
    },
}

#[derive(Deserialize)]
struct Catalog {
    entries: Vec<Entry>,
}

#[derive(Deserialize, Serialize)]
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
        Commands::Search {
            catalog,
            query,
            category,
            limit,
            json,
        } => search(catalog, query, category, limit, json),
    }
}

fn search(
    path: PathBuf,
    query: String,
    category: Option<String>,
    limit: usize,
    json: bool,
) -> ExitCode {
    if query.trim().is_empty() {
        eprintln!("query must not be empty");
        return ExitCode::from(2);
    }
    if limit == 0 {
        eprintln!("limit must be greater than zero");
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

    let matches = matching_entries(&data, &query, category.as_deref(), limit);
    if json {
        match serde_json::to_string_pretty(&matches) {
            Ok(output) => println!("{output}"),
            Err(err) => {
                eprintln!("cannot serialize search results: {err}");
                return ExitCode::from(2);
            }
        }
    } else if matches.is_empty() {
        println!("No catalog entries matched: {query}");
    } else {
        for entry in matches {
            println!(
                "{}\t{}\t{}\t{}\t{}",
                entry.id, entry.name, entry.category, entry.url, entry.scope
            );
        }
    }
    ExitCode::SUCCESS
}

fn matching_entries<'a>(
    catalog: &'a Catalog,
    needle: &str,
    category: Option<&str>,
    limit: usize,
) -> Vec<&'a Entry> {
    let needle = needle.to_lowercase();
    catalog
        .entries
        .iter()
        .filter(|entry| {
            let category_matches = category
                .map(|value| entry.category.eq_ignore_ascii_case(value))
                .unwrap_or(true);
            let haystack = format!(
                "{} {} {} {}",
                entry.name, entry.category, entry.description, entry.id
            )
            .to_lowercase();
            category_matches && haystack.contains(&needle)
        })
        .take(limit)
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sample_catalog() -> Catalog {
        Catalog {
            entries: vec![
                Entry {
                    id: "internet-archive".into(),
                    name: "Internet Archive".into(),
                    category: "archives".into(),
                    description: "Historical public webpages".into(),
                    url: "https://web.archive.org/".into(),
                    scope: "public-web-content".into(),
                },
                Entry {
                    id: "climate-data".into(),
                    name: "Climate Data".into(),
                    category: "environment".into(),
                    description: "Public climate datasets".into(),
                    url: "https://example.org/climate".into(),
                    scope: "public-environment-data".into(),
                },
            ],
        }
    }

    #[test]
    fn search_is_case_insensitive() {
        assert_eq!(
            matching_entries(&sample_catalog(), "INTERNET", None, 50).len(),
            1
        );
    }

    #[test]
    fn search_matches_category_and_identifier() {
        let catalog = sample_catalog();
        assert_eq!(matching_entries(&catalog, "archives", None, 50).len(), 1);
        assert_eq!(
            matching_entries(&catalog, "internet-archive", None, 50).len(),
            1
        );
    }

    #[test]
    fn category_filter_is_exact_and_case_insensitive() {
        assert_eq!(
            matching_entries(&sample_catalog(), "data", Some("ENVIRONMENT"), 50).len(),
            1
        );
    }

    #[test]
    fn result_limit_is_applied() {
        assert_eq!(matching_entries(&sample_catalog(), "a", None, 1).len(), 1);
    }

    #[test]
    fn search_returns_no_match_for_unknown_terms() {
        assert!(matching_entries(&sample_catalog(), "not-in-catalog", None, 50).is_empty());
    }

    #[test]
    fn malformed_catalog_json_is_rejected() {
        assert!(serde_json::from_str::<Catalog>("{not-json").is_err());
    }
}
