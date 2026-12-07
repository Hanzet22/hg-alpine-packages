use clap::{Parser, Subcommand, ValueEnum};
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
        #[arg(long, value_enum, default_value_t = OutputFormat::Txt)]
        format: OutputFormat,
        #[arg(long)]
        json: bool,
        #[arg(long)]
        output: Option<PathBuf>,
    },
    Export {
        #[arg(long)]
        catalog: PathBuf,
        #[arg(long)]
        category: Option<String>,
        #[arg(long, value_enum, default_value_t = OutputFormat::Json)]
        format: OutputFormat,
        #[arg(long)]
        output: Option<PathBuf>,
    },
}

#[derive(Clone, Copy, Debug, Default, Eq, PartialEq, ValueEnum)]
enum OutputFormat {
    #[default]
    Txt,
    Csv,
    Json,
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
    access: Access,
}

#[derive(Deserialize, Serialize)]
struct Access {
    mode: String,
    network: bool,
    authentication: String,
    execution: String,
    integration_status: String,
}

#[derive(Serialize)]
struct RankedEntry<'a> {
    score: u32,
    #[serde(flatten)]
    entry: &'a Entry,
}

fn main() -> ExitCode {
    match Cli::parse().command {
        Commands::Search {
            catalog,
            query,
            category,
            limit,
            format,
            json,
            output,
        } => {
            let format = if json { OutputFormat::Json } else { format };
            search(catalog, query, category, limit, format, output)
        }
        Commands::Export {
            catalog,
            category,
            format,
            output,
        } => export(catalog, category, format, output),
    }
}

fn read_catalog(path: PathBuf) -> Result<Catalog, ExitCode> {
    let raw = match fs::read_to_string(path) {
        Ok(value) => value,
        Err(err) => {
            eprintln!("cannot read catalog: {err}");
            return Err(ExitCode::from(2));
        }
    };
    match serde_json::from_str(&raw) {
        Ok(value) => Ok(value),
        Err(err) => {
            eprintln!("invalid catalog JSON: {err}");
            Err(ExitCode::from(2))
        }
    }
}

fn search(
    path: PathBuf,
    query: String,
    category: Option<String>,
    limit: usize,
    format: OutputFormat,
    output: Option<PathBuf>,
) -> ExitCode {
    if query.trim().is_empty() {
        eprintln!("query must not be empty");
        return ExitCode::from(2);
    }
    if limit == 0 {
        eprintln!("limit must be greater than zero");
        return ExitCode::from(2);
    }

    let data = match read_catalog(path) {
        Ok(value) => value,
        Err(code) => return code,
    };
    let matches = matching_entries(&data, &query, category.as_deref(), limit);
    let rendered = match render_ranked(&matches, format) {
        Ok(value) => value,
        Err(err) => {
            eprintln!("cannot render search results: {err}");
            return ExitCode::from(2);
        }
    };
    write_output(rendered, output)
}

fn export(
    path: PathBuf,
    category: Option<String>,
    format: OutputFormat,
    output: Option<PathBuf>,
) -> ExitCode {
    let data = match read_catalog(path) {
        Ok(value) => value,
        Err(code) => return code,
    };
    let entries: Vec<&Entry> = data
        .entries
        .iter()
        .filter(|entry| {
            category
                .as_deref()
                .map(|value| entry.category.eq_ignore_ascii_case(value))
                .unwrap_or(true)
        })
        .collect();
    let rendered = match render_entries(&entries, format) {
        Ok(value) => value,
        Err(err) => {
            eprintln!("cannot render catalog export: {err}");
            return ExitCode::from(2);
        }
    };
    write_output(rendered, output)
}

fn write_output(content: String, output: Option<PathBuf>) -> ExitCode {
    if let Some(path) = output {
        if let Some(parent) = path.parent().filter(|value| !value.as_os_str().is_empty()) {
            if let Err(err) = fs::create_dir_all(parent) {
                eprintln!("cannot create output directory: {err}");
                return ExitCode::from(2);
            }
        }
        if let Err(err) = fs::write(path, content) {
            eprintln!("cannot write output: {err}");
            return ExitCode::from(2);
        }
    } else {
        print!("{content}");
    }
    ExitCode::SUCCESS
}

fn matching_entries<'a>(
    catalog: &'a Catalog,
    needle: &str,
    category: Option<&str>,
    limit: usize,
) -> Vec<RankedEntry<'a>> {
    let query = needle.trim().to_lowercase();
    let tokens: Vec<&str> = query.split_whitespace().collect();
    let mut matches: Vec<RankedEntry<'a>> = catalog
        .entries
        .iter()
        .filter(|entry| {
            category
                .map(|value| entry.category.eq_ignore_ascii_case(value))
                .unwrap_or(true)
        })
        .filter_map(|entry| {
            let score = relevance_score(entry, &query, &tokens);
            (score > 0).then_some(RankedEntry { score, entry })
        })
        .collect();

    matches.sort_by(|left, right| {
        right
            .score
            .cmp(&left.score)
            .then_with(|| {
                left.entry
                    .name
                    .to_lowercase()
                    .cmp(&right.entry.name.to_lowercase())
            })
            .then_with(|| left.entry.id.cmp(&right.entry.id))
    });
    matches.truncate(limit);
    matches
}

fn relevance_score(entry: &Entry, query: &str, tokens: &[&str]) -> u32 {
    let id = entry.id.to_lowercase();
    let name = entry.name.to_lowercase();
    let category = entry.category.to_lowercase();
    let description = entry.description.to_lowercase();
    let mut score = 0;

    if name == query {
        score += 150;
    } else if name.starts_with(query) {
        score += 100;
    } else if name.contains(query) {
        score += 70;
    }

    if id == query {
        score += 140;
    } else if id.contains(query) {
        score += 60;
    }

    if category == query {
        score += 40;
    } else if category.contains(query) {
        score += 25;
    }

    if description.contains(query) {
        score += 20;
    }

    let mut all_tokens_found = !tokens.is_empty();
    for token in tokens {
        let mut found = false;
        if name.contains(token) {
            score += 12;
            found = true;
        }
        if id.contains(token) {
            score += 10;
            found = true;
        }
        if category.contains(token) {
            score += 8;
            found = true;
        }
        if description.contains(token) {
            score += 3;
            found = true;
        }
        all_tokens_found &= found;
    }
    if all_tokens_found {
        score += 10;
    }
    score
}

fn render_ranked(
    entries: &[RankedEntry<'_>],
    format: OutputFormat,
) -> Result<String, serde_json::Error> {
    match format {
        OutputFormat::Json => {
            serde_json::to_string_pretty(entries).map(|value| format!("{value}\n"))
        }
        OutputFormat::Csv => Ok(render_csv(
            entries.iter().map(|item| (Some(item.score), item.entry)),
            true,
        )),
        OutputFormat::Txt => {
            if entries.is_empty() {
                return Ok("No catalog entries matched.\n".into());
            }
            let mut output = String::new();
            for item in entries {
                output.push_str(&format!(
                    "[score: {}] {} ({}) — {}\n  URL: {}\n  Scope: {}\n  Access: {} (network: {}, auth: {})\n  Integration: {}\n  {}\n\n",
                    item.score,
                    item.entry.name,
                    item.entry.category,
                    item.entry.id,
                    item.entry.url,
                    item.entry.scope,
                    item.entry.access.mode,
                    item.entry.access.network,
                    item.entry.access.authentication,
                    item.entry.access.integration_status,
                    item.entry.description
                ));
            }
            Ok(output)
        }
    }
}

fn render_entries(entries: &[&Entry], format: OutputFormat) -> Result<String, serde_json::Error> {
    match format {
        OutputFormat::Json => {
            serde_json::to_string_pretty(entries).map(|value| format!("{value}\n"))
        }
        OutputFormat::Csv => Ok(render_csv(
            entries.iter().map(|entry| (None, *entry)),
            false,
        )),
        OutputFormat::Txt => {
            let mut output = String::new();
            for entry in entries {
                output.push_str(&format!(
                    "{} ({}) — {}\n  URL: {}\n  Scope: {}\n  Access: {} (network: {}, auth: {})\n  Integration: {}\n  {}\n\n",
                    entry.name,
                    entry.category,
                    entry.id,
                    entry.url,
                    entry.scope,
                    entry.access.mode,
                    entry.access.network,
                    entry.access.authentication,
                    entry.access.integration_status,
                    entry.description
                ));
            }
            Ok(output)
        }
    }
}

fn render_csv<'a>(
    entries: impl Iterator<Item = (Option<u32>, &'a Entry)>,
    include_score: bool,
) -> String {
    let mut output = if include_score {
        String::from("score,id,name,category,description,url,scope,access_mode,network,authentication,integration_status\n")
    } else {
        String::from("id,name,category,description,url,scope,access_mode,network,authentication,integration_status\n")
    };
    for (score, entry) in entries {
        let score = score.map(|value| value.to_string()).unwrap_or_default();
        let mut fields = vec![
            entry.id.clone(),
            entry.name.clone(),
            entry.category.clone(),
            entry.description.clone(),
            entry.url.clone(),
            entry.scope.clone(),
            entry.access.mode.clone(),
            entry.access.network.to_string(),
            entry.access.authentication.clone(),
            entry.access.integration_status.clone(),
        ];
        if include_score {
            fields.insert(0, score);
        }
        output.push_str(
            &fields
                .iter()
                .map(|field| csv_escape(field))
                .collect::<Vec<_>>()
                .join(","),
        );
        output.push('\n');
    }
    output
}
fn csv_escape(value: &str) -> String {
    if value
        .chars()
        .any(|ch| matches!(ch, ',' | '"' | '\n' | '\r'))
    {
        format!("\"{}\"", value.replace('"', "\"\""))
    } else {
        value.to_string()
    }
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
                    access: Access {
                        mode: "web".into(),
                        network: true,
                        authentication: "none-listed".into(),
                        execution: "remote-provider".into(),
                        integration_status: "catalog-reference-only".into(),
                    },
                },
                Entry {
                    id: "climate-data".into(),
                    name: "Climate Data".into(),
                    category: "environment".into(),
                    description: "Public climate datasets".into(),
                    url: "https://example.org/climate".into(),
                    scope: "public-environment-data".into(),
                    access: Access {
                        mode: "web".into(),
                        network: true,
                        authentication: "none-listed".into(),
                        execution: "remote-provider".into(),
                        integration_status: "catalog-reference-only".into(),
                    },
                },
                Entry {
                    id: "archive-index".into(),
                    name: "Archive Index".into(),
                    category: "archives".into(),
                    description: "A directory of archived public resources".into(),
                    url: "https://example.org/archive".into(),
                    scope: "public-web-content".into(),
                    access: Access {
                        mode: "web".into(),
                        network: true,
                        authentication: "none-listed".into(),
                        execution: "remote-provider".into(),
                        integration_status: "catalog-reference-only".into(),
                    },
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
    fn exact_name_ranks_above_description_match() {
        let catalog = sample_catalog();
        let results = matching_entries(&catalog, "archive", None, 50);
        assert_eq!(results[0].entry.id, "archive-index");
        assert!(results[0].score > results[1].score);
    }

    #[test]
    fn category_filter_is_exact_and_case_insensitive() {
        assert_eq!(
            matching_entries(&sample_catalog(), "data", Some("ENVIRONMENT"), 50).len(),
            1
        );
    }

    #[test]
    fn result_limit_is_applied_after_ranking() {
        let catalog = sample_catalog();
        let results = matching_entries(&catalog, "archive", None, 1);
        assert_eq!(results.len(), 1);
        assert_eq!(results[0].entry.id, "archive-index");
    }

    #[test]
    fn search_returns_no_match_for_unknown_terms() {
        assert!(matching_entries(&sample_catalog(), "not-in-catalog", None, 50).is_empty());
    }

    #[test]
    fn csv_values_are_escaped() {
        assert_eq!(csv_escape("one, \"two\""), "\"one, \"\"two\"\"\"");
        assert_eq!(csv_escape("plain"), "plain");
    }

    #[test]
    fn malformed_catalog_json_is_rejected() {
        assert!(serde_json::from_str::<Catalog>("{not-json").is_err());
    }
}
