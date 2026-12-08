# Online OS Emulators

- **Sector ID:** `os-emulators`
- **Review class:** `standard-review`
- **Porting state:** `ported-scaffold`
- **Distribution:** `public`
- **Upstream taxonomy:** [Cyber Detective OSINT tools collection](https://github.com/cipher387/osint_stuff_tool_collection)

## Scope

Use public, aggregate, organization-level, or user-provided data with documented permissions. Preserve attribution, license, provenance, and access constraints; do not expose private-person identity or sensitive personal information.

## Upstream subsectors

- No explicit upstream subsector labels; scope is defined by the sector name and ingestion contract.

## Ingestion contract

- Supported modes: `public-api`, `public-download`, `user-provided-data`
- Pipeline: source discovery → provenance and license capture → bounded acquisition → normalization → minimization/redaction → local export.
- Canonical record: [shared record contract](../../_shared/RECORD.schema.json)
- Provider manifest: [provider manifest contract](../../_shared/PROVIDER-MANIFEST.schema.json)
- Existing AOC adapters: `local-emulator-tool-discovery` and GitHub repository search

## Source references

- [QEMU System Emulation](https://www.qemu.org/docs/master/system/) — Local isolated OS emulation for compatibility and education.

See `data/provider-porting.json` for source scope, authentication, licensing notes and adapter status.

## Documentation references

- [QEMU System Emulation](https://www.qemu.org/docs/master/system/) — Local emulator capability and machine-type discovery.

- [QEMU Documentation](https://www.qemu.org/docs/master/) — System emulation and virtual machine tooling.

- [QEMU System Emulation documentation](https://www.qemu.org/docs/master/system/introduction.html/) — System emulation, virtualization accelerators, devices, storage, networking, and VM management interfaces.

These references describe APIs, standards, formats, libraries, or policies. They do not grant data reuse rights or authorize execution; check provider terms and each dataset's license independently.

## Porting notes

Run `osint sector run os-emulators 'qemu:inventory' --limit 20` to inspect installed QEMU binaries and supported machine types. The command does not launch a guest or open/modify disk images.

This module is part of the public sector tree. The sector supports public GitHub project search and local executable discovery with tools or tools:emulators. It reports installed executable paths only; no emulator is launched and no guest image is modified. Run `osint sector run os-emulators tools:emulators` to inspect local executable availability.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.
