"""Shared utilities for unpacked executable ARGESIM laboratories."""

from .field_loader import (
    FELDPAKETE_INDEX,
    assemble_archive_bytes,
    find_archive_for_member,
    list_field_archives,
    list_field_members,
    load_field_index,
    open_field_archive,
    read_field_member,
    verify_all,
)
from .lab_runtime import (
    apply_runtime_config,
    check_dependencies,
    evaluate_lab_main,
    list_canonical_lab_files,
    load_lab_config,
    parse_and_verify_sha256_manifest,
    run_cpp_self_check,
    run_lab_checks,
    verify_integrity_manifests,
)

__all__ = [
    "FELDPAKETE_INDEX",
    "apply_runtime_config",
    "assemble_archive_bytes",
    "check_dependencies",
    "evaluate_lab_main",
    "find_archive_for_member",
    "list_canonical_lab_files",
    "list_field_archives",
    "list_field_members",
    "load_field_index",
    "load_lab_config",
    "open_field_archive",
    "parse_and_verify_sha256_manifest",
    "read_field_member",
    "run_cpp_self_check",
    "run_lab_checks",
    "verify_all",
    "verify_integrity_manifests",
]
