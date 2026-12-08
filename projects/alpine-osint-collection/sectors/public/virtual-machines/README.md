# Virtual Machines and Linux Distributions

- **Sector ID:** `virtual-machines`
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
- Existing AOC adapters: `local-virtualization-tool-discovery` and GitHub repository search

## Source references

- [libvirt Documentation](https://libvirt.org/docs.html) — Manage VMs and hypervisors owned or administered by the user.

See `data/provider-porting.json` for source scope, authentication, licensing notes and adapter status.

## Documentation references

- [libvirt API](https://libvirt.org/docs.html) and [virsh manual](https://libvirt.org/manpages/virsh.html) — Read-only local hypervisor inventory.

- [libvirt Documentation](https://libvirt.org/docs.html) — Virtualization management API and tools.

- [Alpine Linux User Handbook](https://docs.alpinelinux.org/user-handbook/0.1a/index.html) — Alpine Linux installation guidance and information about system components.

These references describe APIs, standards, formats, libraries, or policies. They do not grant data reuse rights or authorize execution; check provider terms and each dataset's license independently.

## Porting notes

Run `osint sector run virtual-machines 'libvirt:inventory' --limit 20` to inspect the local system libvirt version, host resources and aggregate defined-domain count. Guest names and VM lifecycle operations are excluded; no remote hypervisor is contacted.

This module is part of the public sector tree. The sector supports public GitHub project search and local executable discovery with tools or tools:virtualization. It reports installed executable paths only; no VM, container, network or host service is started or modified. Run `osint sector run virtual-machines tools:virtualization` to inspect local executable availability.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.
