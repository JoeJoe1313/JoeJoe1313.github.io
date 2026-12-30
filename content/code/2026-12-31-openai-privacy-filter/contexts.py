"""The same values in sentences that do or don't say what the value is."""

FRAMES = {
    "address": {
        "named before": "My home address is {}.",
        "named after": "{} is my home address.",
        "bot asked": "What is your home address?\n{}",
        "bot hinted": "Where should we send it?\n{}",
        "not named": "Ship it to {} instead.",
        "alone": "{}",
    },
    "phone": {
        "named before": "My phone number is {}.",
        "named after": "{} is my phone number.",
        "bot asked": "What is your phone number?\n{}",
        "bot hinted": "What number can we reach you on?\n{}",
        "not named": "Try {} after five.",
        "alone": "{}",
    },
    "date of birth": {
        "named before": "My date of birth is {}.",
        "named after": "{} is my date of birth.",
        "bot asked": "What is your date of birth?\n{}",
        "bot hinted": "When were you born?\n{}",
        "not named": "Proof of age for the order: {}.",
        "alone": "{}",
    },
    "name": {
        "named before": "My name is {}.",
        "named after": "{} is my name.",
        "bot asked": "What is your name?\n{}",
        "bot hinted": "Who am I talking to?\n{}",
        "not named": "Please ask for {} at the door.",
        "alone": "{}",
    },
}

VALUES = {
    "address": [
        "12 Baker Lane, Bristol BS1 4ND",
        "Flat 3, 48 Rose Street, Edinburgh",
        "7 Mill Road, Cambridge CB1 2AD",
        "221 Harbour View, Cardiff CF10 4PA",
        "1450 Maple Avenue, Springfield, IL 62704",
        "88 Ocean Drive, Apt 5B, Miami, FL 33139",
        "Lindenstraße 5, 10969 Berlin",
        "14 rue des Lilas, 75011 Paris",
        "ul. Shipka 22, 1504 Sofia",
        "9 Kauri Grove, Wellington 6012",
    ],
    "phone": [
        "+44 20 7946 0123",
        "020 7946 0456",
        "212-555-0143",
        "(415) 555-0187",
        "+1 303 555 0112",
        "+49 30 23125 123",
        "01 99 00 12 34",
        "+33 1 99 00 45 67",
        "0161 496 0321",
        "+44 7700 900123",
    ],
    "date of birth": [
        "14 March 1988",
        "02/11/1975",
        "1990-07-23",
        "June 5, 2001",
        "3 Sept 1969",
        "28.04.1983",
        "11/30/1995",
        "9 January 1952",
        "1979-12-08",
        "17 Aug 1999",
    ],
    "name": [
        "Maria Petrova",
        "Jonas Weber",
        "Oluwaseun Adeyemi",
        "Nguyễn Thị Lan",
        "Camille Laurent",
        "John Smith",
        "Priya Raghunathan",
        "Siobhán Kelly",
        "Dimitar Ivanov",
        "Will Grant",
    ],
}


def sentences():
    """Yield the kind, the context, the text, and where the value is in it."""
    for kind, frames in FRAMES.items():
        for context, frame in frames.items():
            for value in VALUES[kind]:
                start = frame.index("{}")
                yield kind, context, frame.format(value), start, start + len(value)
