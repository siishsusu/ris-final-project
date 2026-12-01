import argparse
import csv
import random
from pathlib import Path


CATEGORIES = [
    "fiction",
    "science",
    "history",
    "technology",
    "business",
    "children",
    "fantasy",
    "biography",
    "education",
    "psychology"
]

FIRST_NAMES = [
    "Olena", "Andrii", "Iryna", "Taras",
    "Sofia", "Maksym", "Daria", "Roman",
    "Kateryna", "Bohdan", "Nadiia", "Oleh"
]

LAST_NAMES = [
    "Shevchenko", "Koval", "Melnyk",
    "Bondar", "Tkachenko", "Kravets",
    "Petrenko", "Boyko", "Moroz", "Lysenko"
]

TITLE_WORDS = [
    "Silent", "Hidden", "Distant", "Bright",
    "Last", "Northern", "Digital", "Ancient",
    "Modern", "Unknown", "Small", "Endless"
]

TITLE_NOUNS = [
    "River", "Garden", "Algorithm", "Library",
    "Journey", "Network", "Memory", "City",
    "Universe", "Experiment", "Forest", "Archive"
]

CITIES = [
    "Kyiv", "Lviv", "Kharkiv", "Odesa",
    "Dnipro", "Ternopil", "Vinnytsia",
    "Chernihiv", "Poltava", "Lutsk"
]


def write_csv(path, header, rows):

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with path.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(rows)


def generate_locations():

    rows = []
    location_id = 1

    for index in range(3):

        city = CITIES[index]

        rows.append([
            location_id,
            f"WH-{index + 1:03d}",
            f"Warehouse {city}",
            "warehouse",
            city
        ])

        location_id += 1

    for index in range(7):

        city = CITIES[index + 3]

        rows.append([
            location_id,
            f"ST-{index + 1:03d}",
            f"Book Store {city}",
            "store",
            city
        ])

        location_id += 1

    return rows


def generate_books(book_count, rng):

    rows = []

    for book_id in range(1, book_count + 1):

        isbn = f"978-{book_id:010d}"

        title = (
            rng.choice(TITLE_WORDS)
            + " "
            + rng.choice(TITLE_NOUNS)
        )

        author = (
            rng.choice(FIRST_NAMES)
            + " "
            + rng.choice(LAST_NAMES)
        )

        category = rng.choice(CATEGORIES)

        publication_year = rng.randint(1980, 2026)

        rows.append([
            book_id,
            isbn,
            title,
            author,
            category,
            publication_year
        ])

    return rows


def generate_inventory(
    book_count,
    locations,
    rng,
    min_qty,
    max_qty,
    hot_stock
):

    rows = []

    for location in locations:

        location_id = location[0]

        for book_id in range(1, book_count + 1):

            qty = rng.randint(min_qty, max_qty)

            if book_id == 1 and location_id == 4:
                qty = hot_stock

            rows.append([
                location_id,
                book_id,
                qty
            ])

    return rows


def generate_demand_events(
    path,
    count,
    scenario,
    book_count,
    location_count,
    rng
):

    rows = []

    for event_id in range(1, count + 1):

        if scenario == "e3_hot_sku":
            book_id = 1
            location_id = 4

        else:
            if rng.random() < 0.80:

                book_id = rng.randint(
                    1,
                    min(20, book_count)
                )

            else:

                book_id = rng.randint(
                    1,
                    book_count
                )

            location_id = rng.randint(
                1,
                location_count
            )

        quantity = 1

        idempotency_key = (
            f"{scenario}-{event_id:09d}"
        )

        scheduled_offset_ms = rng.randint(
            0,
            60000
        )

        rows.append([
            event_id,
            scenario,
            book_id,
            location_id,
            quantity,
            idempotency_key,
            scheduled_offset_ms
        ])

    write_csv(
        path,
        [
            "event_id",
            "scenario",
            "book_id",
            "location_id",
            "quantity",
            "idempotency_key",
            "scheduled_offset_ms"
        ],
        rows
    )


def main():

    parser = argparse.ArgumentParser(
        description="BookFlow data generator"
    )

    parser.add_argument(
        "--books",
        type=int,
        default=20000
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=42
    )

    parser.add_argument(
        "--inventory-min",
        type=int,
        default=5
    )

    parser.add_argument(
        "--inventory-max",
        type=int,
        default=40
    )

    parser.add_argument(
        "--hot-stock",
        type=int,
        default=100
    )

    parser.add_argument(
        "--e3-events",
        type=int,
        default=10000
    )

    parser.add_argument(
        "--overload-events",
        type=int,
        default=50000
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).parent / "output"
    )

    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Allow overwriting existing generated CSV files"
    )
        
    args = parser.parse_args()

    if args.books < 20:
        parser.error("--books must be at least 20")

    if args.inventory_min < 0:
        parser.error("--inventory-min cannot be negative")

    if args.inventory_max < args.inventory_min:
        parser.error("Invalid inventory range")

    if args.hot_stock < 0:
        parser.error("--hot-stock cannot be negative")

    if args.e3_events < 1 or args.overload_events < 1:
        parser.error("Event counts must be positive")

    rng = random.Random(args.seed)

    output = args.output

    expected_files = [
        "books.csv",
        "locations.csv",
        "inventory.csv",
        "e3_hot_sku.csv",
        "overload_mixed.csv"
    ]

    existing_files = []

    for filename in expected_files:

        path = output / filename

        if path.exists():
            existing_files.append(filename)

    if existing_files and not args.overwrite:

        print("ERROR: Output directory already contains generated files.")
        print("Existing files:")

        for filename in existing_files:
            print(f"  - {filename}")

        parser.error(
            "Use a new output directory or explicitly specify --overwrite."
        )

    output.mkdir(
        parents=True,
        exist_ok=True
    )


    locations = generate_locations()

    books = generate_books(
        args.books,
        rng
    )

    inventory = generate_inventory(
        args.books,
        locations,
        rng,
        args.inventory_min,
        args.inventory_max,
        args.hot_stock
    )


    write_csv(
        output / "books.csv",
        [
            "id",
            "isbn",
            "title",
            "author",
            "category",
            "publication_year"
        ],
        books
    )

    write_csv(
        output / "locations.csv",
        [
            "id",
            "code",
            "name",
            "kind",
            "city"
        ],
        locations
    )

    write_csv(
        output / "inventory.csv",
        [
            "location_id",
            "book_id",
            "qty"
        ],
        inventory
    )

    generate_demand_events(
        output / "e3_hot_sku.csv",
        args.e3_events,
        "e3_hot_sku",
        args.books,
        len(locations),
        rng
    )

    generate_demand_events(
        output / "overload_mixed.csv",
        args.overload_events,
        "overload_mixed",
        args.books,
        len(locations),
        rng
    )

    print("BookFlow data generation completed")
    print("-----------------------------------")
    print(f"Books: {len(books)}")
    print(f"Locations: {len(locations)}")
    print(f"Inventory rows: {len(inventory)}")
    print(f"E3 events: {args.e3_events}")
    print(f"Overload events: {args.overload_events}")
    print(f"Hot SKU: book_id=1, location_id=4")
    print(f"Hot stock: {args.hot_stock}")
    print(f"Output: {output.resolve()}")


if __name__ == "__main__":
    main()
