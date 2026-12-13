"""Read-only accounting and restart preservation check for the fixed local project."""

import json
import subprocess
import sys
from pathlib import Path

query = """
SELECT json_build_object(
 'fingerprint', md5(concat(
  (SELECT json_agg(u ORDER BY id)::text FROM users u),
  (SELECT json_agg(e ORDER BY id)::text FROM events e),
  (SELECT json_agg(b ORDER BY id)::text FROM bookings b),
  (SELECT json_agg(s ORDER BY id)::text FROM event_seats s),
  (SELECT json_agg(s ORDER BY booking_id,seat_id)::text FROM booking_seats s))),
 'schema', (SELECT version_num FROM alembic_version),
 'users', (SELECT count(*) FROM users),
 'events', (SELECT count(*) FROM events),
 'bookings', (SELECT count(*) FROM bookings),
 'inventory_violations', (SELECT count(*) FROM events e WHERE
   available_seats<0 OR available_seats>total_capacity OR available_seats<>
   total_capacity-(SELECT COALESCE(sum(tickets),0) FROM bookings b
                  WHERE b.event_id=e.id AND status='confirmed')),
 'duplicate_active_seats', (SELECT count(*) FROM
   (SELECT seat_id FROM booking_seats WHERE active GROUP BY seat_id HAVING count(*)>1) s),
 'active_status_violations', (SELECT count(*) FROM booking_seats s JOIN bookings b
   ON b.id=s.booking_id WHERE s.active<>(b.status='confirmed')),
 'reserved_cardinality_violations', (SELECT count(*) FROM bookings b JOIN events e
   ON e.id=b.event_id WHERE e.seating_mode='reserved' AND b.tickets<>
   (SELECT count(*) FROM booking_seats s WHERE s.booking_id=b.id)),
 'reserved_capacity_violations', (SELECT count(*) FROM events e WHERE
   seating_mode='reserved' AND total_capacity<>
   (SELECT count(*) FROM event_seats s WHERE s.event_id=e.id)),
 'availability', (SELECT json_agg(s ORDER BY event_code) FROM
   (SELECT event_code,available_seats,event_datetime FROM events) s))
"""
command = [
    "docker",
    "compose",
    "--env-file",
    ".verification/phase7-production.env",
    "-f",
    "tools/production/compose.verify.yaml",
    "exec",
    "-T",
    "database",
    "psql",
    "-U",
    "evently_production_check",
    "-d",
    "evently_production_check",
    "-tAc",
    query,
]
result = json.loads(subprocess.check_output(command))
assert result["schema"] == "0005_reserved_seating"
assert result["events"] == 7
assert all(
    result[key] == 0
    for key in result
    if key.endswith("violations") or key == "duplicate_active_seats"
)
assert sorted(event["available_seats"] for event in result["availability"]) == [
    0,
    1,
    1,
    24,
    35,
    36,
    320,
]
before = Path(".verification/phase7-production-before-restart.json")
if sys.argv[1:] == ["--record"]:
    assert not before.exists(), "Preserve earlier evidence"
    before.write_text(json.dumps(result, indent=2) + "\n")
    print(
        "PASS: local production accounting, initial availability "
        "and pre-restart fingerprint recorded"
    )
elif sys.argv[1:] == ["--compare"]:
    assert result == json.loads(before.read_text()), "Restart changed persistent records"
    Path(".verification/phase7-production-after-restart.json").write_text(
        json.dumps(result, indent=2) + "\n"
    )
    print("PASS: repeated migration/seed/admin startup preserved every record and accounting check")
elif sys.argv[1:] == ["--check"]:
    Path(".verification/phase7-production-final-accounting.json").write_text(
        json.dumps(result, indent=2) + "\n"
    )
    print(
        "PASS: final local production inventory, seats, status, "
        "cardinality and catalogue availability"
    )
else:
    raise SystemExit("Use --record, --compare or --check; fixed local target only")
