"""LeafLog: a houseplant care tracker (CISC 450 course project).

Run with:  python3 plantdatabasemain.py
The database file (plantdatabase.db) is created automatically from
plantdatabase.sql the first time the program runs.
"""

import os
import sqlite3
from datetime import date, datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(BASE_DIR, "plantdatabase.db")
SCHEMA_FILE = os.path.join(BASE_DIR, "plantdatabase.sql")
LIGHT_LEVELS = ("low", "medium", "high")


# ---------------------------------------------------------------- setup
def connect_database():
    """Open the database, creating it from the schema file if needed."""
    is_new = not os.path.exists(DB_NAME)
    conn = sqlite3.connect(DB_NAME)
    conn.execute("PRAGMA foreign_keys = ON")
    if is_new:
        with open(SCHEMA_FILE, encoding="utf-8") as f:
            conn.executescript(f.read())
        conn.execute("PRAGMA foreign_keys = ON")
        print("Created a new empty database.")
    return conn


# ---------------------------------------------------------- input helpers
def ask(prompt, required=True):
    """Ask for text. Returns None if blank and not required."""
    while True:
        value = input(prompt).strip()
        if value:
            return value
        if not required:
            return None
        print("This field is required.")


def ask_int(prompt, minimum=None, required=True):
    while True:
        text = input(prompt).strip()
        if not text and not required:
            return None
        try:
            number = int(text)
        except ValueError:
            print("Please enter a whole number.")
            continue
        if minimum is not None and number < minimum:
            print(f"Please enter a number that is at least {minimum}.")
            continue
        return number


def ask_choice(prompt, options, required=True):
    while True:
        text = input(f"{prompt} ({'/'.join(options)}): ").strip().lower()
        if not text and not required:
            return None
        if text in options:
            return text
        print(f"Please choose one of: {', '.join(options)}.")


def ask_date(prompt, required=True):
    while True:
        text = input(prompt).strip()
        if not text and not required:
            return None
        try:
            return datetime.strptime(text, "%Y-%m-%d").strftime("%Y-%m-%d")
        except ValueError:
            print("Please use the format YYYY-MM-DD.")


def ask_datetime(prompt):
    """Accepts YYYY-MM-DD or YYYY-MM-DD HH:MM. Blank means right now."""
    while True:
        text = input(prompt).strip()
        if not text:
            return datetime.now().strftime("%Y-%m-%d %H:%M")
        for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d"):
            try:
                return datetime.strptime(text, fmt).strftime("%Y-%m-%d %H:%M")
            except ValueError:
                pass
        print("Use YYYY-MM-DD or YYYY-MM-DD HH:MM (or press Enter for now).")


def print_rows(headers, rows):
    """Print rows as an aligned text table."""
    if not rows:
        print("(nothing to show)")
        return
    table = [[("" if v is None else str(v)) for v in row] for row in rows]
    widths = [max(len(h), *(len(r[i]) for r in table)) for i, h in enumerate(headers)]
    print(" | ".join(h.ljust(w) for h, w in zip(headers, widths)))
    print("-+-".join("-" * w for w in widths))
    for row in table:
        print(" | ".join(v.ljust(w) for v, w in zip(row, widths)))


def pick(conn, title, sql, params=()):
    """List (id, label) rows and make the user choose a valid id. None if empty/cancel."""
    rows = conn.execute(sql, params).fetchall()
    if not rows:
        print(f"No {title} available.")
        return None
    print(f"\nChoose a {title}:")
    for row_id, label in rows:
        print(f"  {row_id}: {label}")
    valid = {row[0] for row in rows}
    while True:
        text = input("Enter the id (or press Enter to cancel): ").strip()
        if not text:
            return None
        if text.isdigit() and int(text) in valid:
            return int(text)
        print("That id is not in the list.")


def pick_plant(conn):
    return pick(
        conn, "plant",
        "SELECT p.plant_id, p.nickname || ' (' || s.common_name || ', ' || l.name || ')' "
        "FROM Plant p JOIN Species s ON s.species_id = p.species_id "
        "JOIN Location l ON l.location_id = p.location_id ORDER BY p.nickname",
    )


def pick_species(conn):
    return pick(conn, "species",
                "SELECT species_id, common_name FROM Species ORDER BY common_name")


def pick_location(conn):
    return pick(conn, "location",
                "SELECT location_id, name || ' - ' || COALESCE(room, '') "
                "FROM Location ORDER BY name")


def pick_tag(conn):
    return pick(conn, "tag", "SELECT tag_id, tag_name FROM Tag ORDER BY tag_name")


# ------------------------------------------------- R1: manage plants
def add_plant(conn):
    species_id = pick_species(conn)
    if species_id is None:
        print("Add a species first (Species menu).")
        return
    location_id = pick_location(conn)
    if location_id is None:
        print("Add a location first (Locations menu).")
        return
    nickname = ask("Nickname: ")
    acquired = ask_date("Acquired date (YYYY-MM-DD): ")
    age = ask_int("Age in months when acquired: ", minimum=0)
    conn.execute(
        "INSERT INTO Plant (species_id, location_id, nickname, acquired_date, "
        "age_months_at_acquisition) VALUES (?, ?, ?, ?, ?)",
        (species_id, location_id, nickname, acquired, age),
    )
    conn.commit()
    print("Plant added.")


def view_all_plants(conn):
    rows = conn.execute(
        "SELECT p.plant_id, p.nickname, s.common_name, l.name, p.acquired_date, "
        "p.age_months_at_acquisition FROM Plant p "
        "JOIN Species s ON s.species_id = p.species_id "
        "JOIN Location l ON l.location_id = p.location_id ORDER BY p.plant_id"
    ).fetchall()
    print_rows(["ID", "Nickname", "Species", "Location", "Acquired", "Age (mo)"], rows)


def view_plant_details(conn):
    plant_id = pick_plant(conn)
    if plant_id is None:
        return
    p = conn.execute(
        "SELECT p.nickname, p.acquired_date, p.age_months_at_acquisition, "
        "s.common_name, s.scientific_name, s.water_interval_days, s.light_needs, "
        "l.name, l.room, l.light_level FROM Plant p "
        "JOIN Species s ON s.species_id = p.species_id "
        "JOIN Location l ON l.location_id = p.location_id WHERE p.plant_id = ?",
        (plant_id,),
    ).fetchone()
    print(f"\n=== {p[0]} (plant {plant_id}) ===")
    print(f"Acquired: {p[1]}, age at acquisition: {p[2]} months")
    print(f"Species: {p[3]} ({p[4]}), water every {p[5]} days, light: {p[6]}")
    print(f"Location: {p[7]} / {p[8]} (light: {p[9]})")

    tags = conn.execute(
        "SELECT t.tag_name FROM Plant_Tag pt JOIN Tag t ON t.tag_id = pt.tag_id "
        "WHERE pt.plant_id = ? ORDER BY t.tag_name", (plant_id,)).fetchall()
    print("Tags:", ", ".join(t[0] for t in tags) if tags else "none")

    print("\nWatering history:")
    print_rows(["When", "ml", "Notes"], conn.execute(
        "SELECT watered_at, amount_ml, notes FROM Watering WHERE plant_id = ? "
        "ORDER BY watered_at DESC", (plant_id,)).fetchall())
    print("\nScheduled waterings:")
    print_rows(["Date", "Status"], conn.execute(
        "SELECT scheduled_date, status FROM Scheduled_Watering WHERE plant_id = ? "
        "ORDER BY scheduled_date", (plant_id,)).fetchall())
    print("\nNotes:")
    print_rows(["Date", "Note"], conn.execute(
        "SELECT note_date, note_text FROM Plant_Note WHERE plant_id = ? "
        "ORDER BY note_date", (plant_id,)).fetchall())


def edit_plant(conn):
    plant_id = pick_plant(conn)
    if plant_id is None:
        return
    print("\nWhat would you like to change?")
    print("1. Nickname\n2. Species\n3. Location\n4. Acquired date\n5. Age at acquisition\n6. Cancel")
    choice = input("Choose 1-6: ").strip()
    if choice == "1":
        column, value = "nickname", ask("New nickname: ")
    elif choice == "2":
        column, value = "species_id", pick_species(conn)
    elif choice == "3":
        column, value = "location_id", pick_location(conn)
    elif choice == "4":
        column, value = "acquired_date", ask_date("New acquired date (YYYY-MM-DD): ")
    elif choice == "5":
        column, value = "age_months_at_acquisition", ask_int("New age in months: ", minimum=0)
    else:
        return
    if value is None:
        print("Cancelled.")
        return
    conn.execute(f"UPDATE Plant SET {column} = ? WHERE plant_id = ?", (value, plant_id))
    conn.commit()
    print("Plant updated.")


def remove_plant(conn):
    plant_id = pick_plant(conn)
    if plant_id is None:
        return
    print("This also deletes the plant's waterings, schedule, tags, and notes.")
    if input("Type YES to confirm: ").strip() == "YES":
        conn.execute("DELETE FROM Plant WHERE plant_id = ?", (plant_id,))
        conn.commit()
        print("Plant removed.")
    else:
        print("Cancelled.")


# ------------------------------------------------ R2: manage locations
def add_location(conn):
    name = ask("Location name (e.g. Kitchen windowsill): ")
    room = ask("Room: ", required=False)
    light = ask_choice("Light level", LIGHT_LEVELS, required=False)
    conn.execute("INSERT INTO Location (name, room, light_level) VALUES (?, ?, ?)",
                 (name, room, light))
    conn.commit()
    print("Location added.")


def view_locations(conn):
    print_rows(["ID", "Name", "Room", "Light"], conn.execute(
        "SELECT location_id, name, room, light_level FROM Location ORDER BY location_id"
    ).fetchall())


def plants_in_location(conn):
    location_id = pick_location(conn)
    if location_id is None:
        return
    print_rows(["ID", "Nickname", "Species"], conn.execute(
        "SELECT p.plant_id, p.nickname, s.common_name FROM Plant p "
        "JOIN Species s ON s.species_id = p.species_id WHERE p.location_id = ? "
        "ORDER BY p.nickname", (location_id,)).fetchall())


# --------------------------------------------------- R3: species catalog
def add_species(conn):
    common = ask("Common name: ")
    scientific = ask("Scientific name: ", required=False)
    interval = ask_int("Recommended watering interval (days): ", minimum=1)
    light = ask_choice("Light needs", LIGHT_LEVELS, required=False)
    conn.execute(
        "INSERT INTO Species (common_name, scientific_name, water_interval_days, "
        "light_needs) VALUES (?, ?, ?, ?)", (common, scientific, interval, light))
    conn.commit()
    print("Species added.")


def view_species(conn):
    print_rows(["ID", "Common name", "Scientific name", "Water every (days)", "Light"],
               conn.execute("SELECT species_id, common_name, scientific_name, "
                            "water_interval_days, light_needs FROM Species "
                            "ORDER BY species_id").fetchall())


# ------------------------------------------- R4/R5/R6: watering records
def record_watering(conn):
    plant_id = pick_plant(conn)
    if plant_id is None:
        return
    when = ask_datetime("When (YYYY-MM-DD HH:MM, Enter for now): ")
    amount = ask_int("Amount of water (ml): ", minimum=0)
    notes = ask("Notes (optional): ", required=False)
    conn.execute("INSERT INTO Watering (plant_id, watered_at, amount_ml, notes) "
                 "VALUES (?, ?, ?, ?)", (plant_id, when, amount, notes))
    conn.commit()
    print("Watering recorded.")


def watering_counts(conn):
    print_rows(["ID", "Plant", "Times watered"], conn.execute(
        "SELECT p.plant_id, p.nickname, COUNT(w.watering_id) FROM Plant p "
        "LEFT JOIN Watering w ON w.plant_id = p.plant_id "
        "GROUP BY p.plant_id ORDER BY COUNT(w.watering_id) DESC, p.nickname").fetchall())


def last_watered(conn):
    print("Last watering of each plant:")
    print_rows(["ID", "Plant", "Last watered"], conn.execute(
        "SELECT p.plant_id, p.nickname, MAX(w.watered_at) FROM Plant p "
        "LEFT JOIN Watering w ON w.plant_id = p.plant_id "
        "GROUP BY p.plant_id ORDER BY p.nickname").fetchall())
    row = conn.execute(
        "SELECT p.nickname, w.watered_at FROM Watering w "
        "JOIN Plant p ON p.plant_id = w.plant_id "
        "ORDER BY w.watered_at DESC, w.watering_id DESC LIMIT 1").fetchone()
    if row:
        print(f"\nMost recently watered plant overall: {row[0]} on {row[1]}")
    else:
        print("\nNo plant has been watered yet.")


# --------------------------------------- R7/R8/R9/R10: scheduling
def schedule_watering(conn):
    plant_id = pick_plant(conn)
    if plant_id is None:
        return
    when = ask_date("Date to water (YYYY-MM-DD): ")
    conn.execute("INSERT INTO Scheduled_Watering (plant_id, scheduled_date, status) "
                 "VALUES (?, ?, 'PENDING')", (plant_id, when))
    conn.commit()
    print("Watering scheduled.")


def plants_due_on_date(conn):
    when = ask_date("Date to check (YYYY-MM-DD): ")
    print_rows(["Schedule ID", "Plant", "Species", "Location", "Status"], conn.execute(
        "SELECT sw.schedule_id, p.nickname, s.common_name, l.name, sw.status "
        "FROM Scheduled_Watering sw JOIN Plant p ON p.plant_id = sw.plant_id "
        "JOIN Species s ON s.species_id = p.species_id "
        "JOIN Location l ON l.location_id = p.location_id "
        "WHERE sw.scheduled_date = ? ORDER BY p.nickname", (when,)).fetchall())


def complete_scheduled_watering(conn):
    schedule_id = pick(
        conn, "pending scheduled watering",
        "SELECT sw.schedule_id, sw.scheduled_date || ' - ' || p.nickname "
        "FROM Scheduled_Watering sw JOIN Plant p ON p.plant_id = sw.plant_id "
        "WHERE sw.status = 'PENDING' ORDER BY sw.scheduled_date, p.nickname")
    if schedule_id is None:
        return
    print("1. Mark as done (records a watering)\n2. Mark as skipped\n3. Cancel")
    choice = input("Choose 1-3: ").strip()
    if choice == "1":
        plant_id = conn.execute("SELECT plant_id FROM Scheduled_Watering "
                                "WHERE schedule_id = ?", (schedule_id,)).fetchone()[0]
        when = ask_datetime("When it was watered (Enter for now): ")
        amount = ask_int("Amount of water (ml): ", minimum=0)
        notes = ask("Notes (optional): ", required=False)
        cur = conn.execute("INSERT INTO Watering (plant_id, watered_at, amount_ml, notes) "
                           "VALUES (?, ?, ?, ?)", (plant_id, when, amount, notes))
        conn.execute("UPDATE Scheduled_Watering SET status = 'DONE', "
                     "fulfilled_watering_id = ? WHERE schedule_id = ?",
                     (cur.lastrowid, schedule_id))
        conn.commit()  # watering + link are saved together
        print("Marked done and watering recorded.")
    elif choice == "2":
        conn.execute("UPDATE Scheduled_Watering SET status = 'SKIPPED' "
                     "WHERE schedule_id = ?", (schedule_id,))
        conn.commit()
        print("Marked skipped.")


def overdue_plants(conn):
    today = date.today().strftime("%Y-%m-%d")
    # Due date = last watering (or acquired date if never watered) + species interval.
    rows = conn.execute(
        "SELECT plant_id, nickname, common_name, last_watered, due FROM ("
        "  SELECT p.plant_id, p.nickname, s.common_name, MAX(w.watered_at) AS last_watered,"
        "         date(COALESCE(MAX(w.watered_at), p.acquired_date), "
        "              '+' || s.water_interval_days || ' days') AS due "
        "  FROM Plant p JOIN Species s ON s.species_id = p.species_id "
        "  LEFT JOIN Watering w ON w.plant_id = p.plant_id GROUP BY p.plant_id"
        ") WHERE due < ? ORDER BY due", (today,)).fetchall()
    print(f"Plants overdue for water as of {today}:")
    print_rows(["ID", "Plant", "Species", "Last watered", "Was due"], rows)


# ----------------------------------------------------- R11: tags
def attach_tag(conn):
    plant_id = pick_plant(conn)
    if plant_id is None:
        return
    print("\n1. Use an existing tag\n2. Create a new tag")
    choice = input("Choose 1-2: ").strip()
    if choice == "2":
        name = ask("New tag name: ").lower()
        conn.execute("INSERT OR IGNORE INTO Tag (tag_name) VALUES (?)", (name,))
        tag_id = conn.execute("SELECT tag_id FROM Tag WHERE tag_name = ?",
                              (name,)).fetchone()[0]
    elif choice == "1":
        tag_id = pick_tag(conn)
        if tag_id is None:
            return
    else:
        return
    conn.execute("INSERT OR IGNORE INTO Plant_Tag (plant_id, tag_id) VALUES (?, ?)",
                 (plant_id, tag_id))
    conn.commit()
    print("Tag attached.")


def plants_with_tag(conn):
    tag_id = pick_tag(conn)
    if tag_id is None:
        return
    print_rows(["ID", "Plant", "Species", "Location"], conn.execute(
        "SELECT p.plant_id, p.nickname, s.common_name, l.name FROM Plant_Tag pt "
        "JOIN Plant p ON p.plant_id = pt.plant_id "
        "JOIN Species s ON s.species_id = p.species_id "
        "JOIN Location l ON l.location_id = p.location_id "
        "WHERE pt.tag_id = ? ORDER BY p.nickname", (tag_id,)).fetchall())


# ------------------------------------------------- R12: care notes
def add_note(conn):
    plant_id = pick_plant(conn)
    if plant_id is None:
        return
    when = ask_date("Note date (YYYY-MM-DD): ")
    text = ask("Note: ")
    conn.execute("INSERT INTO Plant_Note (plant_id, note_date, note_text) "
                 "VALUES (?, ?, ?)", (plant_id, when, text))
    conn.commit()
    print("Note added.")


def view_notes(conn):
    plant_id = pick_plant(conn)
    if plant_id is None:
        return
    print_rows(["Date", "Note"], conn.execute(
        "SELECT note_date, note_text FROM Plant_Note WHERE plant_id = ? "
        "ORDER BY note_date", (plant_id,)).fetchall())


# ------------------------------------------------------------ menus
MENUS = {
    "Plants": [
        ("Add a plant", add_plant), ("View all plants", view_all_plants),
        ("View one plant in detail", view_plant_details),
        ("Edit a plant", edit_plant), ("Remove a plant", remove_plant)],
    "Locations": [
        ("Add a location", add_location), ("View locations", view_locations),
        ("View plants in a location", plants_in_location)],
    "Species": [("Add a species", add_species), ("View species", view_species)],
    "Waterings": [
        ("Record a watering", record_watering),
        ("How many times each plant was watered", watering_counts),
        ("Last watered / most recently watered plant", last_watered)],
    "Schedule": [
        ("Schedule a future watering", schedule_watering),
        ("Plants to water on a date", plants_due_on_date),
        ("Complete or skip a scheduled watering", complete_scheduled_watering),
        ("Overdue plants", overdue_plants)],
    "Tags": [
        ("Tag a plant (new or existing tag)", attach_tag),
        ("List plants with a tag", plants_with_tag)],
    "Notes": [("Add a care note", add_note), ("View a plant's notes", view_notes)],
}


def run_action(conn, action):
    """Run one action; database errors are reported instead of crashing."""
    try:
        action(conn)
    except sqlite3.IntegrityError as error:
        conn.rollback()
        message = str(error)
        if "UNIQUE" in message:
            print("That name already exists. Names must be unique.")
        else:
            print(f"Could not save that: {message}")
    except sqlite3.Error as error:
        conn.rollback()
        print(f"Database error: {error}")


def submenu(conn, title):
    options = MENUS[title]
    while True:
        print(f"\n--- {title} ---")
        for number, (label, _) in enumerate(options, start=1):
            print(f"{number}. {label}")
        print("0. Back")
        choice = input("Choose: ").strip()
        if choice == "0":
            return
        if choice.isdigit() and 1 <= int(choice) <= len(options):
            run_action(conn, options[int(choice) - 1][1])
        else:
            print("Invalid choice.")


def main():
    conn = connect_database()
    titles = list(MENUS)
    try:
        while True:
            print("\n=== LeafLog: Houseplant Care Tracker ===")
            for number, title in enumerate(titles, start=1):
                print(f"{number}. {title}")
            print("0. Exit")
            choice = input("Choose: ").strip()
            if choice == "0":
                print("Goodbye!")
                break
            if choice.isdigit() and 1 <= int(choice) <= len(titles):
                submenu(conn, titles[int(choice) - 1])
            else:
                print("Invalid choice.")
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye!")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
