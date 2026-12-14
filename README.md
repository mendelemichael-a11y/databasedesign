# LeafLog: Houseplant Care Tracker (CISC 450, Group 15)

Command-line app (Python 3 + SQLite) for tracking houseplants, waterings, schedules, tags, and notes.

## Run
    python3 plantdatabasemain.py

No packages to install (uses Python's built-in `sqlite3`).

## Files
- `plantdatabasemain.py` - the program (menus for Plants, Locations, Species, Waterings, Schedule, Tags, Notes)
- `plantdatabase.sql` - schema (8 tables, foreign keys, UNIQUE/CHECK constraints)
- `plantdatabase.db` - database preloaded with sample data
- `sample_data.sql` - the sample data

## Start fresh
Delete `plantdatabase.db` and run the program: it recreates an empty database from `plantdatabase.sql`.
To reload the demo data: `sqlite3 plantdatabase.db < sample_data.sql`
