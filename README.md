# HG Alpine Packages

Custom Alpine Linux packages maintained by Hanzet22.

## Packages

| Package | Version | Description |
|---|---|---|
| hg-hello | 1.0.0-r0 | Hello-world utility |
| alpine-osint-collection | 0.6.0-r0 | Python + Rust public-source registry and research CLI |

## Alpine OSINT Collection

Alpine OSINT Collection (AOC) is an online-capable registry of 144 curated public-source research services, documented APIs, upstream CLI tools, and local processing utilities. Its Python CLI and Rust core currently provide local catalog validation, search, display, and export; direct provider adapters are not yet implemented.

The catalog distinguishes remote services from local tools and records access, network, authentication, execution, and integration status. Use only public sources and assets you own or are explicitly authorized to assess. AOC is not intended for private-person tracking, identity inference, credential discovery, leaked-data lookup, or targeting.

Project documentation and source code are maintained in `projects/alpine-osint-collection/`; the Alpine package recipe is in `aports/testing/alpine-osint-collection/`.

## Build and CI

The AOC package recipe targets `aarch64` and `x86_64`. GitHub Actions validates the catalog, Python CLI, Rust core, APKBUILD metadata, pinned source checksum, Alpine smoke behavior, and package builds for both architectures. CI artifacts are temporary workflow outputs, not a published APK repository or release.

Build the package in an Alpine Linux environment with `abuild`.

## License

See [LICENSE](LICENSE) for the repository license and the AOC project directory for upstream attribution and license details.
