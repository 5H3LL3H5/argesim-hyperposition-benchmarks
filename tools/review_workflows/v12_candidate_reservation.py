"""Durable persistence for the offline local Gate 5 reservation."""

import os

from tools.review_workflows import project_control


def _persist(path, record):
    project_control._atomic_write_json_ascii(path, record)
    # The writer fsyncs the file. Persist its renamed directory entry before returning.
    directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
