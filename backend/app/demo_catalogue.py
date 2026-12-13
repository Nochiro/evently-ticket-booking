"""Original fictional programme definitions; consumed only by the opt-in seed."""

from dataclasses import dataclass


@dataclass(frozen=True)
class DemoEvent:
    code: str
    name: str
    venue: str
    category: str
    price: str
    capacity: int
    booked: int
    days: int
    description: str
    rows: int = 0
    columns: int = 0


CATALOGUE = (
    DemoEvent(
        "STORIES",
        "Stories after sunset",
        "Chapter House, Bengaluru",
        "Literature",
        "180.00",
        40,
        39,
        2,
        "An intimate evening of new voices and familiar stories. "
        "One last place at the table: book it, then cancel through My Bookings to try again.",
        5,
        8,
    ),
    DemoEvent(
        "ORBIT",
        "An evening in orbit",
        "Paper Hall, Bengaluru",
        "Music",
        "350.00",
        40,
        16,
        4,
        "Unhurried rhythms and an intimate listening room. "
        "Settle into a numbered seat for a small ensemble with a spacious sound.",
        5,
        8,
    ),
    DemoEvent(
        "CINEMA",
        "Cinema night",
        "Lantern Cinema, Bengaluru",
        "Film",
        "240.00",
        96,
        60,
        5,
        "A fictional short-film programme and a conversation after "
        "the credits. Eight rows face the screen, with a central aisle.",
        8,
        12,
    ),
    DemoEvent(
        "LISTEN",
        "The listening room",
        "Little House, Bengaluru",
        "Music",
        "200.00",
        24,
        24,
        6,
        "An acoustic evening close enough to hear every note. "
        "All twenty-four numbered places are genuinely booked in this demonstration.",
        4,
        6,
    ),
    DemoEvent(
        "JAZZ",
        "Jazz after dark",
        "The Copper Room, Bengaluru",
        "Jazz",
        "650.00",
        120,
        85,
        7,
        "Brass, brushes and late-evening improvisation. "
        "A larger seated room with ten rows and a little room to choose.",
        10,
        12,
    ),
    DemoEvent(
        "WORKSHOP",
        "Creative workshop",
        "The Sunroom, Bengaluru",
        "Workshop",
        "450.00",
        30,
        29,
        8,
        "Materials, conversation and a slower pace. "
        "Choose your own place at the communal tables; one ticket remains.",
    ),
    DemoEvent(
        "FESTIVAL",
        "Open air festival",
        "Meadow Commons, Bengaluru",
        "Festival",
        "750.00",
        500,
        180,
        9,
        "An open-air afternoon of music and making. "
        "General admission: bring your curiosity and find your own patch of lawn.",
    ),
)
