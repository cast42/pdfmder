"""Seeded Dutch text, tables and figures. All names and numbers are made up."""

from __future__ import annotations

import random
from typing import Literal

from benchmarks.synthetic.model import Figure, FigureKind, ListBlock, Paragraph, Table, TableStyle

TableKind = Literal["measurements", "actions", "costs", "links"]

PLACES = ["Meerbeek", "Oudland", "Zandhoven-Oost", "Leiebos", "Kreekdijk", "Hoogveld", "Beverhoek", "Molenrode", "Vaartkant", "Lindelo", "Schorrebroek", "Doornwijk"]  # fmt: skip
CROPS = ["grasland", "aardappelen", "wintertarwe", "snijma\u00efs", "suikerbieten", "prei", "voederbieten", "klaver"]
SOILS = ["zandleem", "zware klei", "lemig zand", "zandgrond", "poldergrond", "leemgrond"]
MONTHS = ["januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus", "september", "oktober", "november", "december"]  # fmt: skip
HEADINGS = [
    "Waarom meten we de bodemkwaliteit?", "Resultaten van het voorbije seizoen", "Aandachtspunten voor de praktijk",
    "Invloed van het weer", "Kosten en baten", "Werkwijze op het proefveld", "Wat betekent dit voor uw bedrijf?",
    "Waterhuishouding en berging", "Organische stof opbouwen", "Bemesting op maat", "Verdichting voorkomen",
    "Vergelijking tussen de percelen", "Biodiversiteit langs de akkerrand", "Volgende stappen", "Bemonstering en analyse",
    "Ervaringen van landbouwers", "Regels en termijnen", "Conclusies",
]  # fmt: skip

SENTENCES = [
    "In {place} daalde het nitraatgehalte van {a} naar {b} mg per liter, vooral op percelen met {crop}.",
    "De metingen van {month} tonen dat {soil} gemiddeld {n} mm water extra vasthoudt.",
    "Bij een bandenspanning van {d} bar bleef de indringingsweerstand onder de grens van {e} MPa.",
    "Het proefveld in {place} leverde {a} ton droge stof per hectare op, tegenover {b} ton in het jaar voordien.",
    "Wie pas na {day} {month} bemest, verliest volgens de berekening ongeveer {n} % van de werkzame stikstof.",
    "Een groenbedekker na {crop} levert jaarlijks zo'n {k} kg effectieve organische stof per hectare.",
    "De landbouwers in {place} kozen voor een ondiepe grondbewerking van hoogstens {n} cm.",
    "Op {soil} is de draagkracht in {month} vaak te laag om met een volle mestkar het perceel op te rijden.",
    "Het verschil tussen beide behandelingen bedroeg {d} procentpunt en was niet in elk jaar even duidelijk.",
    "Neem per perceel minstens {n} steken en meng die tot \u00e9\u00e9n representatief staal.",
    "De pH steeg van {e} naar {f} nadat er {k} kg kalk per hectare was toegediend.",
    "Tijdens de natte weken van {month} stond het grondwater in {place} amper {n} cm onder het maaiveld.",
    "Een bredere akkerrand trok {n} soorten wilde bijen aan, waarvan er {small} eerder niet waargenomen waren.",
    "De investering van \u20ac {k} verdient zich bij de huidige prijzen in ongeveer {small} jaar terug.",
    "Zonder bijkomende maatregelen loopt de afspoeling naar de beek op tot {a} kg per hectare.",
    "Percelen met {crop} reageerden trager op de droogte dan percelen met {crop2}.",
    "Het organischekoolstofgehalte in de bouwvoor lag in {place} tussen {d} % en {e} %.",
    "Controleer de werkdiepte opnieuw zodra de ondergrond vochtiger wordt dan {n} %.",
    "De proef liep over {small} groeiseizoenen en omvatte {n} herhalingen per behandeling.",
    "Regenwormen verbeteren de bodemstructuur: in {place} telden we er {a} per vierkante meter.",
    "Vaste rijpaden beperken de bereden oppervlakte tot {n} % van het perceel.",
    "Door de lage temperaturen kwam de mineralisatie in {month} pas laat op gang.",
    "Het spreidingsverlies bleef met een sleepslang beperkt tot {d} kg ammoniak per hectare.",
    "Leg de resultaten naast het teeltplan en pas de tweede gift aan als het verschil groter is dan {n} eenheden.",
]
EMPHASIS = [
    "**Let op:** rijd nooit op een perceel dat natter is dan de veldcapaciteit van {n} %.",
    "Lees ook de toelichting in [het meetprotocol](https://voorbeeld.example/protocol/{k}) voor {month}.",
    "Het begrip *effectieve organische stof* slaat op wat na {small} jaar nog in de bodem aanwezig is.",
    "Vooral de combinatie van **ondiep bewerken** en *vroeg inzaaien* gaf in {place} een beter resultaat.",
]
ITEMS = [
    "Meet de bodemvochtigheid op {n} cm diepte.", "Kies banden met een druk onder {d} bar.",
    "Zaai de groenbedekker v\u00f3\u00f3r {day} september.", "Bewaar het staal koel, bij hoogstens {small} \u00b0C.",
    "Noteer het perceelnummer en de vorige teelt ({crop}).", "Beperk de aslast tot {small} ton.",
    "Herhaal de meting na {n} dagen.", "Laat een strook van {small} m langs de waterloop onbemest.",
    "Vergelijk de uitslag met de streefzone voor {soil}.", "Plan de kalkgift in {month}.",
]  # fmt: skip
ACTIONS = [
    ("Ondergrond opentrekken", "Alleen zinvol als de storende laag dieper ligt dan {n} cm en de grond voldoende droog is. Controleer dat vooraf met een spade op minstens {small} plaatsen."),
    ("Groenbedekker inzaaien", "Zaai een mengsel van {n} kg per hectare binnen de week na de oogst van {crop}. Een later tijdstip geeft duidelijk minder bodembedekking."),
    ("Bufferstrook aanleggen", "Houd {small} meter vrij van bemesting en bewerking. Maai \u00e9\u00e9n keer per jaar en voer het maaisel af naar {place}."),
    ("Drijfmest verdunnen", "Meng {small} delen mest met \u00e9\u00e9n deel water, zodat de mest sneller in de grond dringt en de uitstoot met ongeveer {n} % daalt."),
    ("Bodemstaal nemen", "Neem {n} steken in een zigzagpatroon en vermijd wendakkers, oude mesthopen en natte plekken. Lever het staal binnen {small} dagen af."),
    ("Peilgestuurde drainage", "Stel het peil in {month} hoger af om water vast te houden. Verlaag het {n} dagen voor de eerste veldwerken."),
    ("Teeltrotatie verruimen", "Wissel {crop} af met een diepwortelend gewas en keer pas na {small} jaar terug op hetzelfde perceel."),
    ("Bandenspanning aanpassen", "Laat de druk zakken tot {d} bar bij veldwerk op {soil}. Gebruik een drukwisselsysteem voor vervoer over de weg."),
]  # fmt: skip
CAPTIONS: dict[str, list[str]] = {
    "bar": ["Gemiddelde opbrengst per perceel", "Stikstofresidu per teelt", "Waterberging per bodemtype"],
    "line": ["Verloop van het grondwaterpeil", "Bodemvocht tijdens het groeiseizoen", "Mineralisatie per maand"],
    "landscape": ["Proefveld bij aanvang van de teelt", "Perceel na het inzaaien van de groenbedekker"],
    "micrograph": ["Kruimelstructuur onder de microscoop", "Bodemaggregaten na zes weken"],
    "map": ["Ligging van de meetpunten langs de beek", "Zones met verhoogd risico op afspoeling"],
    "infographic": ["Opbouw van het bodemprofiel van maaiveld tot grondwater"],
}
ALTS = {
    "bar": "Staafdiagram", "line": "Lijndiagram", "landscape": "Foto van een akker",
    "micrograph": "Microscoopbeeld van de bodem", "map": "Kaart met meetpunten", "infographic": "Doorsnede van de bodem",
}  # fmt: skip


class Writer:
    """Produces numbered, reproducible Dutch content for one document."""

    def __init__(self, seed: int) -> None:
        self.rng = random.Random(seed)
        self.tables = 0
        self.figures = 0
        self._headings: list[str] = []
        self._sentences: list[str] = []

    def number(self, low: float, high: float, digits: int = 0) -> str:
        """Return a number in Dutch notation."""
        text = f"{self.rng.uniform(low, high):,.{digits}f}"
        return text.translate(str.maketrans({",": ".", ".": ","}))

    def fill(self, template: str) -> str:
        """Replace the slots in a template with random values."""
        crop, crop2 = self.rng.sample(CROPS, 2)
        return template.format(
            place=self.rng.choice(PLACES), crop=crop, crop2=crop2, soil=self.rng.choice(SOILS),
            month=self.rng.choice(MONTHS), day=self.rng.randint(2, 28), n=self.rng.randint(11, 48),
            small=self.rng.randint(3, 9), k=self.number(1100, 9800), a=self.number(41, 98, 1), b=self.number(12, 40, 1),
            d=self.number(0.6, 1.9, 1), e=self.number(2.1, 5.4, 1), f=self.number(5.6, 7.2, 1),
        )  # fmt: skip

    def heading(self) -> str:
        """Return a heading that this document has not used yet, for as long as there are any."""
        if not self._headings:
            self._headings = self.rng.sample(HEADINGS, len(HEADINGS))
        return self._headings.pop()

    def text(self, sentences: int, *, rich: bool = False) -> str:
        """Return running text."""
        chosen = []
        for _ in range(sentences):
            if not self._sentences:
                self._sentences = self.rng.sample(SENTENCES, len(SENTENCES))
            chosen.append(self._sentences.pop())
        if rich:
            chosen[self.rng.randrange(sentences)] = self.rng.choice(EMPHASIS)
        return " ".join(self.fill(s) for s in chosen)

    def paragraphs(self, count: int, *, sentences: int = 4) -> list[Paragraph]:
        """Return paragraphs, some of them with emphasis or a link."""
        return [
            Paragraph(self.text(max(2, sentences + self.rng.randint(-1, 1)), rich=self.rng.random() < 0.35))
            for _ in range(count)
        ]

    def bullets(self, count: int, *, ordered: bool = False) -> ListBlock:
        """Return a list."""
        return ListBlock([self.fill(item) for item in self.rng.sample(ITEMS, count)], ordered)

    def callout(self) -> Paragraph:
        """Return a worked example in a tinted box."""
        dose, content = self.rng.randint(15, 40), self.rng.randint(3, 9)
        text = f"**Rekenvoorbeeld:** {dose} ton stalmest \u00d7 {content} kg stikstof per ton = {dose * content} kg stikstof per hectare."
        return Paragraph(text, "callout")

    def figure(
        self, kind: FigureKind, aspect: float = 0.6, *, splittable: bool = False, detach_caption: bool = False
    ) -> Figure:
        """Return a numbered figure."""
        self.figures += 1
        title = self.rng.choice(CAPTIONS[kind])
        names = {
            "bar": ["Zand", "Leem", "Klei", "Veen", "Polder"],
            "line": ["mrt", "apr", "mei", "jun", "jul", "aug", "sep"],
        }
        data = [(name, float(self.rng.randint(12, 95))) for name in names.get(kind, [])]
        return Figure(
            caption=f"**Figuur {self.figures}.** {title}, {self.rng.choice(PLACES)} ({self.rng.randint(2021, 2026)}).",
            alt=f"{ALTS[kind]}: {title.lower()}", kind=kind, aspect=aspect, splittable=splittable,
            detach_caption=detach_caption, data=data, unit="ton/ha" if kind == "bar" else "mm", seed=self.rng.randrange(10**6),
        )  # fmt: skip

    def table(
        self, kind: TableKind, rows: int, *, style: TableStyle = "grid", narrow: bool = False, repeat_header: bool = True,
        continued_label: bool = False, split_rows: bool = False,
    ) -> Table:  # fmt: skip
        """Return a numbered table.

        Args:
            narrow: Use fewer columns so that the table fits in a text column.
        """
        self.tables += 1
        body: list[list[str]] = []
        for i in range(rows):
            match kind:
                case "measurements":
                    place = f"{PLACES[i % len(PLACES)]} {i // len(PLACES) + 1}"
                    ph = self.number(5.1, 7.4, 1)
                    nitrate = self.number(8, 96, 1) if self.rng.random() > 0.08 else ""
                    row = [f"P{i + 1:02d}", place, ph, nitrate]
                    if not narrow:
                        row[2:2] = [self.rng.choice(SOILS)]
                        row += [self.number(0.9, 4.2, 2), self.number(90, 990)]
                case "actions":
                    name, description = ACTIONS[i % len(ACTIONS)]
                    row = [str(i + 1), f"**{name}**", self.fill(description)]
                    if not narrow:
                        row.append(self.fill("{month} | {place}"))
                case "costs":
                    amount, price = self.rng.randint(2, 60), self.rng.randint(12, 480)
                    row = [
                        f"{ACTIONS[i % len(ACTIONS)][0]} ({self.rng.choice(PLACES)})",
                        str(amount),
                        f"{price},00",
                        f"{amount * price},00",
                    ]
                    if narrow:
                        row = [row[0], row[3]]
                case "links":
                    code = f"D-{self.rng.randint(1000, 9999)}"
                    row = [
                        code,
                        f"[{ACTIONS[i % len(ACTIONS)][0]}](https://voorbeeld.example/fiches/{code.lower()}?taal=nl)",
                        self.fill("{day} {month} 2026"),
                    ]
                    if not narrow:
                        row.append(self.rng.choice(["ja", "nee", "", "in opmaak"]))
            body.append(row)
        shapes: dict[str, tuple[str, list[str], list[float], str, int]] = {
            "measurements": ("Meetresultaten per meetpunt", ["Code", "Meetpunt", "Bodem", "pH", "Nitraat (mg/l)", "C (%)", "Neerslag (mm)"], [1, 2.8, 1.9, 0.9, 1.4, 1, 1.5], "lllrrrr", 0),
            "actions": ("Maatregelen en toelichting", ["Nr.", "Maatregel", "Toelichting", "Periode | plaats"], [0.6, 2, 5, 2], "llll", 3),
            "costs": ("Kostenraming per maatregel", ["Post", "Aantal", "Prijs (\u20ac)", "Totaal (\u20ac)"], [4, 1, 1.2, 1.4], "lrrr", 0),
            "links": ("Beschikbare fiches", ["Fiche", "Onderwerp", "Datum", "Gedrukt"], [1.1, 3, 2, 1.2], "llll", 3),
        }  # fmt: skip
        title, header, widths, align, keep = shapes[kind]
        if narrow:
            columns = {"measurements": [0, 1, 3, 4], "costs": [0, 3]}.get(kind, list(range(keep)))
            header, widths = [header[c] for c in columns], [widths[c] for c in columns]
            align = "".join(align[c] for c in columns)
            if kind == "measurements":
                widths = [1.1, 2.7, 0.9, 1.6]
            elif kind == "costs":
                widths = [2.4, 1.4]
        return Table(
            caption=f"**Tabel {self.tables}.** {title}, {self.rng.choice(PLACES)}.", header=header, rows=body, widths=widths,
            align=align, style=style, repeat_header=repeat_header, continued_label=continued_label, split_rows=split_rows,
        )  # fmt: skip
