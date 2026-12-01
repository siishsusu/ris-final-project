import argparse
import csv
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"

DEFAULT_BOOKS_CSV = OUTPUT_DIR / "books.csv"
DEFAULT_LOCATIONS_CSV = OUTPUT_DIR / "locations.csv"
DEFAULT_OUTPUT_CSV = OUTPUT_DIR / "demand_events.csv"


def read_csv_rows(path):

    if not path.exists():
        raise FileNotFoundError(f"Input CSV not found: {path}")

    with path.open(
        "r",
        encoding="utf-8",
        newline=""
    ) as source:

        reader = csv.DictReader(source)

        if reader.fieldnames is None:
            raise ValueError(f"CSV has no header: {path}")

        rows = []

        for row in reader:
            rows.append(row)

    return rows


def get_store_ids(locations_csv):

    locations = read_csv_rows(locations_csv)
    store_ids = []

    for location in locations:

        if location["kind"] == "store":
            store_ids.append(int(location["id"]))

    if not store_ids:
        raise ValueError("No store locations found.")

    return store_ids


def get_book_ids(books_csv):

    books = read_csv_rows(books_csv)
    book_ids = []

    for book in books:
        book_ids.append(int(book["id"]))

    if not book_ids:
        raise ValueError("No books found.")

    return book_ids


def parse_as_of(value):

    if value is None:
        return datetime.now(timezone.utc)

    normalized = value.replace("Z", "+00:00")
    result = datetime.fromisoformat(normalized)

    if result.tzinfo is None:
        raise ValueError("--as-of must include a timezone.")

    return result.astimezone(timezone.utc)


def generate_events(
    store_ids,
    book_ids,
    count,
    seed,
    as_of,
    window_hours
):

    rng = random.Random(seed)
    rows = []

    window_seconds = window_hours * 60 * 60
    hot_book_ids = book_ids[:min(20, len(book_ids))]

    for event_id in range(1, count + 1):

        if rng.random() < 0.80:
            book_id = rng.choice(hot_book_ids)
        else:
            book_id = rng.choice(book_ids)

        store_id = rng.choice(store_ids)
        quantity = rng.randint(1, 3)

        offset_seconds = rng.randrange(window_seconds)

        occurred_at = (
            as_of - timedelta(seconds=offset_seconds)
        )

        rows.append([
            event_id,
            store_id,
            book_id,
            quantity,
            occurred_at.isoformat()
        ])

    return rows


def write_csv(path, rows):

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with path.open(
        "w",
        encoding="utf-8",
        newline=""
    ) as target:

        writer = csv.writer(target)

        writer.writerow([
            "id",
            "store_id",
            "book_id",
            "qty",
            "occurred_at"
        ])

        writer.writerows(rows)


def main():

    parser = argparse.ArgumentParser(
        description="Generate historical BookFlow demand events."
    )

    parser.add_argument(
        "--count",
        type=int,
        default=50000
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=20261201
    )

    parser.add_argument(
        "--window-hours",
        type=int,
        default=168
    )

    parser.add_argument(
        "--as-of",
        type=str,
        default=None,
        help="Reference timestamp in ISO 8601 format with timezone."
    )

    parser.add_argument(
        "--books-csv",
        type=Path,
        default=DEFAULT_BOOKS_CSV
    )

    parser.add_argument(
        "--locations-csv",
        type=Path,
        default=DEFAULT_LOCATIONS_CSV
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_CSV
    )

    parser.add_argument(
        "--overwrite",
        action="store_true"
    )

    args = parser.parse_args()

    if args.count < 1:
        parser.error("--count must be positive")

    if args.window_hours < 1:
        parser.error("--window-hours must be positive")

    metadata_path = args.output.with_name(
        "demand_events_metadata.json"
    )

    existing_files = []

    if args.output.exists():
        existing_files.append(args.output)

    if metadata_path.exists():
        existing_files.append(metadata_path)

    if existing_files and not args.overwrite:

        print("ERROR: Demand event output already exists.")

        for path in existing_files:
            print(f"  - {path}")

        parser.error(
            "Use a new output path or specify --overwrite."
        )

    store_ids = get_store_ids(args.locations_csv)
    book_ids = get_book_ids(args.books_csv)

    as_of = parse_as_of(args.as_of)
    window_start = as_of - timedelta(
        hours=args.window_hours
    )

    rows = generate_events(
        store_ids=store_ids,
        book_ids=book_ids,
        count=args.count,
        seed=args.seed,
        as_of=as_of,
        window_hours=args.window_hours
    )

    write_csv(args.output, rows)

    metadata = {
        "event_count": args.count,
        "seed": args.seed,
        "window_hours": args.window_hours,
        "window_start": window_start.isoformat(),
        "as_of": as_of.isoformat(),
        "store_ids": store_ids,
        "book_count": len(book_ids),
        "quantity_min": 1,
        "quantity_max": 3
    }

    metadata_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with metadata_path.open(
        "w",
        encoding="utf-8"
    ) as target:

        json.dump(
            metadata,
            target,
            indent=4
        )

    print("Demand event generation completed.")
    print("-----------------------------------")
    print(f"Events: {len(rows)}")
    print(f"Stores: {len(store_ids)}")
    print(f"Books: {len(book_ids)}")
    print(f"Window start: {window_start.isoformat()}")
    print(f"Reference time: {as_of.isoformat()}")
    print(f"Seed: {args.seed}")
    print(f"CSV: {args.output.resolve()}")
    print(f"Metadata: {metadata_path.resolve()}")


if __name__ == "__main__":
    main()
