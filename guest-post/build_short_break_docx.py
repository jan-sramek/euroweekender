"""Write the revised short-break article to Downloads as .docx."""

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent
IMAGES = ROOT / "images"
OUT = Path.home() / "Downloads" / "How-to-Plan-a-European-Short-Break.docx"

NAVY = RGBColor(0x1A, 0x36, 0x5D)
BODY = RGBColor(0x22, 0x22, 0x22)
MUTED = RGBColor(0x55, 0x55, 0x55)
LINK = "0563C1"


def set_run_font(run, name="Calibri", size=11, bold=False, italic=False, color=BODY):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = color


def add_hyperlink(paragraph, text: str, url: str) -> None:
    part = paragraph.part
    r_id = part.relate_to(url, RT.HYPERLINK, is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    new_run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), LINK)
    underline = OxmlElement("w:u")
    underline.set(qn("w:val"), "single")
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), "22")
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), "Calibri")
    rFonts.set(qn("w:hAnsi"), "Calibri")
    rPr.append(rFonts)
    rPr.append(color)
    rPr.append(underline)
    rPr.append(sz)
    new_run.append(rPr)
    t = OxmlElement("w:t")
    t.set(qn("xml:space"), "preserve")
    t.text = text
    new_run.append(t)
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)


def add_mixed(paragraph, text: str, size=11, color=BODY) -> None:
    parts = text.split("**")
    for i, part in enumerate(parts):
        if not part:
            continue
        run = paragraph.add_run(part)
        set_run_font(run, size=size, bold=(i % 2 == 1), color=color)


def p(doc, text: str, *, space_after=10, space_before=0):
    para = doc.add_paragraph()
    pf = para.paragraph_format
    pf.space_after = Pt(space_after)
    pf.space_before = Pt(space_before)
    pf.line_spacing = 1.17
    add_mixed(para, text)
    return para


def heading(doc, text: str) -> None:
    para = doc.add_heading(text, level=1)
    for run in para.runs:
        run.font.color.rgb = NAVY
        run.font.name = "Calibri"
    para.paragraph_format.space_before = Pt(16)
    para.paragraph_format.space_after = Pt(8)


def bullet(doc, text: str) -> None:
    para = doc.add_paragraph(style="List Bullet")
    para.paragraph_format.space_after = Pt(3)
    para.paragraph_format.line_spacing = 1.15
    if para.runs:
        para.runs[0].text = ""
    add_mixed(para, text)


def picture(doc, filename: str, cap: str) -> None:
    para = doc.add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.paragraph_format.space_before = Pt(8)
    para.paragraph_format.space_after = Pt(0)
    run = para.add_run()
    run.add_picture(str(IMAGES / filename), width=Inches(6.1))
    cap_p = doc.add_paragraph()
    cap_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap_p.paragraph_format.space_before = Pt(4)
    cap_p.paragraph_format.space_after = Pt(12)
    r = cap_p.add_run(cap)
    set_run_font(r, size=9, italic=True, color=MUTED)


def build() -> Path:
    doc = Document()
    for section in doc.sections:
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)
        section.left_margin = Cm(2.2)
        section.right_margin = Cm(2.2)
        section.top_margin = Cm(2.0)
        section.bottom_margin = Cm(2.0)

    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)
    style.font.color.rgb = BODY

    title = doc.add_paragraph()
    title.paragraph_format.space_after = Pt(6)
    run = title.add_run("How to Plan a European Short Break Without Wasting Time")
    set_run_font(run, size=22, bold=True, color=NAVY)

    byline = doc.add_paragraph()
    byline.paragraph_format.space_after = Pt(14)
    run = byline.add_run("Jan Sramek  ·  euroweekender.com")
    set_run_font(run, size=11, italic=True, color=MUTED)

    p(
        doc,
        "I like the Friday version of travel. Office, then a plane, then a tram announcement in a language that is not yours. You do not need two weeks in August for that. Thursday night out and Sunday back already counts, if you do not spend half the weekend repairing bad decisions.",
    )
    p(
        doc,
        "On a long holiday a late train is a story. On a three-day city break it is Saturday. You have lost a third of the trip and you still have to be at a gate on Sunday with clothes that are clean enough. That is why I plan these like logistics with a walk at the end, not like a mini grand tour.",
    )

    picture(
        doc,
        "friday-evening-departure.png",
        "Friday evening is the easy part. The wasted hours usually hide in the airport transfer and the inbound time.",
    )

    heading(doc, "Pick the shape of the weekend before you pick the postcard")
    p(
        doc,
        "Everyone starts with a list. Prague, Rome, Barcelona, Amsterdam, Lisbon. All fine. Wrong first question.",
    )
    p(
        doc,
        "The first question is when you actually land, and when you actually have to leave for the airport on the way home.",
    )
    p(
        doc,
        "Friday 19:40 out and Sunday 16:10 back is a different holiday from Friday 09:05 and Sunday 08:50. The map will not tell you that. A 23:10 inbound to Rome Ciampino is not “Rome.” It is a bus, if the bus is still running.",
    )
    p(
        doc,
        "I treat “90 minutes in the air” as a hobby number. Door-to-hotel is the one that matters:",
        space_after=6,
    )
    for item in [
        "getting to the departure airport (Prague is easy; a 05:40 departure from a field you have never used is not)",
        "the two hours we all still allow at security, even when it is quiet",
        "the flight",
        "bags, or the small joy of not having bags",
        "the transfer: train, coach, or the taxi you take because you missed the last bus",
        "then still the metro or walk from the room to anywhere you wanted to be",
    ]:
        bullet(doc, item)
    p(
        doc,
        "Do that sum before you fall in love with a fare. Bergamo is not Milan. Charleroi is not Brussels. Beauvais is a project. Bratislava is sometimes a kinder Friday than Vienna, depending on the timetable.",
        space_before=8,
    )
    p(
        doc,
        "The slightly less famous city with a 25-minute train often beats the postcard city with a 90-minute coach and a late inbound.",
    )

    heading(doc, "Steal one day from the working week")
    p(
        doc,
        "I used to guard annual leave as if spending it on a long weekend were frivolous. Then I noticed that one Friday off, or one Monday, is what turns a cramped hop into a trip that actually has a morning in it.",
    )
    p(
        doc,
        "Thursday after work is the version I like when the roster allows it. Friday stops being “travel plus a tired dinner” and becomes a day. Sunday evening home keeps Sunday as a city day instead of a queue.",
    )
    p(
        doc,
        "Public holidays do the same job with less heroism. A Thursday holiday glued to a weekend is sitting on the calendar. People still book Saturday–Sunday in those weeks and then complain the hotels have lost their minds.",
    )
    p(
        doc,
        "Remote work is the other door. I would not stroll through it. Some employers are fine with a laptop in another EU country for two days. Some are not. Tax, devices, client data — not a vibe. Ask first.",
    )
    p(
        doc,
        "I have done the “I’ll take the morning calls from the apartment” version. It works if the wifi works and you did not also book a 09:00 walking tour. It does not work if you pretend both are possible.",
    )

    heading(doc, "The cheap flight is often the expensive afternoon")
    p(
        doc,
        "A €50 return still makes me smile. I built a searcher around the fact that those fares exist. I still do not buy them with my eyes closed.",
    )
    p(
        doc,
        "A 19:00 arrival and a 23:40 arrival can be twenty euros apart. The second one eats Friday. You get to the room, you eat something forgettable, you sleep. That was night one.",
    )
    p(
        doc,
        "Sunday morning out is the same theft from the other end. You will spend Saturday evening thinking about the alarm. I would rather pay a bit more and keep Sunday until late afternoon — then take the worse fare only if the inbound still meets a train that exists.",
    )
    p(
        doc,
        "Useful hours in the city. That is the currency. Not the cheapest cell in the grid.",
    )
    p(
        doc,
        "Late inbound plus a cabin bag is sometimes fine. Late inbound plus hold luggage plus a bus that gave up at 23:00 is how you donate the “saving” to a taxi driver.",
    )

    heading(doc, "Treat the airport as part of the ticket")
    p(
        doc,
        "European cities collect airports. One is close. One is where the low-cost aircraft actually go.",
    )
    p(
        doc,
        "Before I pay I want boring answers: train or only a coach? How often after 22:00? How long at my landing time, not the brochure “from 45 minutes”? What does the Sunday night version look like?",
    )
    p(
        doc,
        "If the honest answer is taxi or nothing, I add €35–60 and the best part of an hour, then decide if the fare is still clever.",
    )
    p(
        doc,
        "I have saved the price of a decent lunch on the ticket and spent it on a cab because the last airport bus and my aircraft were not on speaking terms. Time is on the receipt even when the airline left it off.",
    )

    picture(
        doc,
        "secondary-airport-apron.png",
        "The cheap aircraft often parks here. Budget the bus, or the fare is fiction.",
    )

    heading(doc, "Pay for a room you can stumble home to")
    p(
        doc,
        "I do not need a view of the cathedral. I need a tram that still runs after a second glass of wine.",
    )
    p(
        doc,
        "Two stops out on a frequent metro is often the sweet spot. The bargain out by the ring road — 40 minutes each way — looks sharp on a booking site at 23:12 on a Tuesday. It looks less sharp the third time you are on a platform with sore feet and a museum ticket for 10:00.",
    )
    p(
        doc,
        "On a short break I sleep near the evening: dinner, a walk, streets after dark. If that is €25 more for the whole stay, it is not a splurge. It is buying the trip back.",
    )
    p(
        doc,
        "You will not notice at checkout. You will notice when you are choosing between going out and sitting on the bed because getting home is a project.",
    )

    picture(
        doc,
        "saturday-city-square.png",
        "If getting back here takes 40 minutes, you will skip the evening. That is the real cost of the cheap room.",
    )

    heading(doc, "Stop collecting sights")
    p(doc, "“12 things you must do” is how Saturday becomes a commute.")
    p(
        doc,
        "I pick two or three things I would actually be annoyed to miss. The rest can wait. Rome will still be there. So will the viewpoint from the reel.",
    )
    p(
        doc,
        "Must / would-like / maybe. It sounds like a spreadsheet. It is a permission slip to stay in a museum when it is good, or to follow a street because the light is stupid and lovely.",
    )
    p(
        doc,
        "If the day is a chain of timed tickets, one late tram and Saturday turns hostile.",
    )

    heading(doc, "Walk a neighbourhood, not a numbered list")
    p(
        doc,
        "Open the map. If three of the “musts” sit in one corner, that is Friday afternoon or Saturday morning. Eat there. Do not cross town for item four because a blog ranked it.",
    )
    p(
        doc,
        "The bit that was not on the list is usually what you mention later. You do not mention the fourth church you speed-walked through to stay on schedule.",
    )

    heading(doc, "Book the scarce things. Leave holes.")
    p(
        doc,
        "Timed-entry museums, the restaurant you have been threatening to try since 2019, a popular show in high season: yes, book. Random Saturday lunch: no.",
    )
    p(
        doc,
        "Too many reservations and you start living by the phone clock. A delayed outbound already stole Friday. You do not need a 13:30 table to steal Saturday too.",
    )
    p(doc, "Gaps look unprofessional in a plan. They feel like a holiday.")

    heading(doc, "Pack as if you will walk, because you will")
    p(
        doc,
        "Three nights. One small bag. Shoes you already trust. Check the rain, take a layer, stop inventing outfits.",
    )
    p(
        doc,
        "Centres look tiny and then you walk 18,000 steps because “it’s only twenty minutes” five times. Your feet keep the receipts.",
    )
    p(
        doc,
        "Cabin bag only also means you skip the carousel and you still make the last airport bus you would have missed while waiting for a suitcase that looks like everyone else’s suitcase.",
    )

    picture(
        doc,
        "same-day-city-pause.png",
        "Empty hours are not a failure of planning. They are usually the bit you remember.",
    )

    heading(doc, "Empty hours are not wasted hours")
    p(
        doc,
        "The urge to “use” a short trip is how it starts to feel like work with nicer architecture.",
    )
    p(
        doc,
        "Coffee that takes 40 minutes. A long lunch. The river. A park. A district the guidebook shrugs at. You will not photograph every dome. You might remember the evening you got slightly lost and did not immediately correct it.",
    )
    p(doc, "I would rather come home under-museumed than over-scheduled.")

    heading(doc, "Add up the whole weekend, not the headline fare")
    p(
        doc,
        "Flight, transfer, room, local transport, food, and the hours the timetable stole. A €50 ticket into a remote field with a Sunday 07:25 check-in can lose to a €75 ticket into a city airport that gives you Friday night.",
    )
    p(
        doc,
        "Same with the hotel. A bit more for a frequent tram is often cheaper than taxis and lost evenings.",
    )

    para = doc.add_paragraph()
    para.paragraph_format.space_after = Pt(10)
    para.paragraph_format.line_spacing = 1.17
    add_mixed(
        para,
        "If you do not mind which city, that is when a weekend searcher is actually useful. I built ",
    )
    add_hyperlink(para, "cheap weekend flights across Europe", "https://euroweekender.com/en/")
    add_mixed(
        para,
        " for the unglamorous version of this: which place fits this Friday-to-Sunday, not which place looked nicest on a list from 2016.",
    )

    p(doc, "The right weekend is sometimes not the city you opened the tab for.")

    heading(doc, "You do not have to finish the city")
    p(
        doc,
        "Leave Thursday if you can. Or Friday after work. Take the one day of leave if it unlocks a morning. Get back before the week has opinions.",
    )
    p(
        doc,
        "Match the trip to the hours. Look at the airport. Sleep somewhere you can walk from in the evening. Do not pack six sights into an afternoon. Sit down.",
    )
    p(
        doc,
        "You will not finish the city. Good. A few meals, a lot of pavement, two or three days when the language on the tram is not yours. That is already the thing.",
    )

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT))
    return OUT


if __name__ == "__main__":
    path = build()
    print(path)
    print(path.stat().st_size)
