# Isolated checkpoint recovery fixture

Run `PYTHONDONTWRITEBYTECODE=1 python3 checkpoint_recovery.py test` on
Linux. Independent subprocesses terminate before publishing an event
generation, after atomic rename and after directory fsync. Both recovery
paths match the uninterrupted integer fixture byte for byte with a single
stable event. Corrupt or incomplete generations fall back to the last
verified state, wrong verified run binding stops, and a second local writer
is refused. No event has an external side effect in this test.

This is single-host, same-filesystem process-recovery evidence. It does not
test power loss, actual coupled C++ solver state, compiler/ABI compatibility,
chunk sizes, or access across cloud jobs. Neither M62 nor M63 is passed.
