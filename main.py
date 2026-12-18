import threading
import time
from pathlib import Path
import tkinter as tk
from tkinter import filedialog

import pygame

from parser import parse


pygame.init()

BREEDTE = 800
HOOGTE = 600

screen = pygame.display.set_mode((BREEDTE, HOOGTE))
pygame.display.set_caption("Ledenlijst verwerken")
clock = pygame.time.Clock()

# Tkinter is alleen nodig voor de bestandskiezer.
root = tk.Tk()
root.withdraw()

# Kleuren
ACHTERGROND = (242, 245, 249)
KAART = (255, 255, 255)
TEKST = (31, 41, 55)
SUBTEKST = (107, 114, 128)
BLAUW = (37, 99, 235)
BLAUW_HOVER = (29, 78, 216)
RAND = (226, 232, 240)
GROEN = (22, 163, 74)
ROOD = (220, 38, 38)
WIT = (255, 255, 255)

# Lettertypes
titel_font = pygame.font.SysFont("arial", 34, bold=True)
tekst_font = pygame.font.SysFont("arial", 20)
klein_font = pygame.font.SysFont("arial", 16)
knop_font = pygame.font.SysFont("arial", 20, bold=True)

knop = pygame.Rect(245, 270, 310, 60)

# Pas dit aan als je parser een andere map gebruikt.
output_map = Path("./output").resolve()

# Mogelijke statussen: "wachten", "laden", "klaar", "fout"
status = "wachten"
foutmelding = ""


def log(bericht):
    """Toont een tijdstip en bericht in de terminal."""
    tijdstip = time.strftime("%H:%M:%S")
    print(f"[{tijdstip}] {bericht}", flush=True)


def kies_bestand():
    log("Bestandskiezer wordt geopend...")

    pad = filedialog.askopenfilename(
        title="Kies je ledenlijst",
        filetypes=[("Excel-bestanden", "*.xlsx")],
    )

    log("Bestandskiezer heeft het pad teruggegeven.")
    return pad


def verwerk_bestand(pad):
    global status, foutmelding

    log(f"Bestand gekozen: {pad}")
    log("Parsing begint...")

    start = time.perf_counter()

    try:
        parse(pad)

        duur = time.perf_counter() - start
        log(f"Parsing klaar na {duur:.2f} seconden.")
        status = "klaar"

    except Exception as fout:
        duur = time.perf_counter() - start
        log(f"Fout na {duur:.2f} seconden: {fout}")

        foutmelding = str(fout)
        status = "fout"


def teken_gecentreerde_tekst(tekst, font, kleur, midden_x, y):
    afbeelding = font.render(tekst, True, kleur)
    positie = afbeelding.get_rect(midtop=(midden_x, y))
    screen.blit(afbeelding, positie)


def splits_tekst(tekst, font, maximale_breedte):
    """Splitst tekst in regels die binnen de beschikbare breedte passen."""
    woorden = tekst.split()
    regels = []
    regel = ""

    for woord in woorden:
        nieuwe_regel = f"{regel} {woord}".strip()

        if font.size(nieuwe_regel)[0] <= maximale_breedte:
            regel = nieuwe_regel
        else:
            if regel:
                regels.append(regel)

            regel = woord

    if regel:
        regels.append(regel)

    return regels


def teken_scherm():
    screen.fill(ACHTERGROND)

    kaart = pygame.Rect(80, 65, 640, 470)
    pygame.draw.rect(screen, KAART, kaart, border_radius=18)
    pygame.draw.rect(screen, RAND, kaart, width=1, border_radius=18)

    teken_gecentreerde_tekst(
        "Ledenlijst verwerken",
        titel_font,
        TEKST,
        BREEDTE // 2,
        110,
    )

    teken_gecentreerde_tekst(
        "Kies een Excel-bestand om te beginnen.",
        tekst_font,
        SUBTEKST,
        BREEDTE // 2,
        165,
    )

    muis_op_knop = knop.collidepoint(pygame.mouse.get_pos())

    if muis_op_knop and status != "laden":
        knop_kleur = BLAUW_HOVER
    else:
        knop_kleur = BLAUW

    pygame.draw.rect(screen, knop_kleur, knop, border_radius=10)

    knoptekst = knop_font.render("Kies je ledenlijst", True, WIT)
    screen.blit(knoptekst, knoptekst.get_rect(center=knop.center))

    if status == "laden":
        aantal_puntjes = (pygame.time.get_ticks() // 400) % 4
        laadtekst = "Bezig met verwerken" + "." * aantal_puntjes

        teken_gecentreerde_tekst(
            laadtekst,
            tekst_font,
            BLAUW,
            BREEDTE // 2,
            370,
        )

    elif status == "klaar":
        teken_gecentreerde_tekst(
            "Klaar! Je bestanden staan in de outputmap.",
            tekst_font,
            GROEN,
            BREEDTE // 2,
            365,
        )

        pad_regels = splits_tekst(str(output_map), klein_font, 550)

        for index, regel in enumerate(pad_regels):
            teken_gecentreerde_tekst(
                regel,
                klein_font,
                SUBTEKST,
                BREEDTE // 2,
                405 + index * 22,
            )

    elif status == "fout":
        teken_gecentreerde_tekst(
            "Er is iets misgegaan tijdens het verwerken.",
            tekst_font,
            ROOD,
            BREEDTE // 2,
            365,
        )

        fout_regels = splits_tekst(foutmelding, klein_font, 550)

        for index, regel in enumerate(fout_regels[:3]):
            teken_gecentreerde_tekst(
                regel,
                klein_font,
                ROOD,
                BREEDTE // 2,
                405 + index * 22,
            )

    pygame.display.flip()


running = True

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        elif (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and status != "laden"
        ):
            if knop.collidepoint(event.pos):
                bestandspad = kies_bestand()

                if bestandspad:
                    log("Thread wordt gestart...")

                    status = "laden"
                    foutmelding = ""

                    # De verwerking gebeurt op een aparte thread,
                    # zodat de laadanimatie blijft bewegen.
                    threading.Thread(
                        target=verwerk_bestand,
                        args=(bestandspad,),
                        daemon=True,
                    ).start()

                    log("Thread is gestart.")

                else:
                    log("Geen bestand gekozen.")

    teken_scherm()
    clock.tick(60)

root.destroy()
pygame.quit()