from krantjes import OUTPUT_FILE, exporteer_wijkverantwoordelijken_info
from ledenlijstGenerator import OUTPUT_FOLDER, createPdf

ACTIES = [
    {
        "naam": "Ledenlijsten maken",
        "functie": createPdf,
        "klaar_tekst": "De ledenlijsten zijn aangemaakt.",
        "uitvoer": OUTPUT_FOLDER,
    },
    {
        "naam": "Wijkverantwoordelijken exporteren",
        "functie": exporteer_wijkverantwoordelijken_info,
        "klaar_tekst": "De wijkverantwoordelijken zijn geëxporteerd.",
        "uitvoer": OUTPUT_FILE,
    },
]