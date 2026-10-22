"""Build the guest-post Word document and copy it to Downloads."""

from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent
IMAGES = ROOT / "images"
OUT = Path.home() / "Downloads" / "European-Weekend-Flights-Guest-Post.docx"

NAVY = RGBColor(0x1A, 0x36, 0x5D)
BODY = RGBColor(0x22, 0x22, 0x22)
MUTED = RGBColor(0x55, 0x55, 0x55)
LINK = "0563C1"
ACCENT = RGBColor(0xC4, 0x56, 0x1A)


def set_run_font(run, name="Calibri", size=11, bold=False, italic=False, color=BODY):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = color


def shade_cell(cell, hex_color: str) -> None:
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), hex_color)
    shd.set(qn("w:val"), "clear")
    tcPr.append(shd)


def set_cell_borders(cell) -> None:
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcBorders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "CCCCCC")
        tcBorders.append(el)
    tcPr.append(tcBorders)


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
    """Render **bold** segments inside a paragraph."""
    parts = text.split("**")
    for i, part in enumerate(parts):
        if not part:
            continue
        run = paragraph.add_run(part)
        set_run_font(run, size=size, bold=(i % 2 == 1), color=color)


def p(doc, text: str, *, space_after=10, space_before=0, size=11, first_line=True):
    para = doc.add_paragraph()
    pf = para.paragraph_format
    pf.space_after = Pt(space_after)
    pf.space_before = Pt(space_before)
    pf.line_spacing = 1.15
    if first_line:
        pf.first_line_indent = Cm(0)
    add_mixed(para, text, size=size)
    return para


def heading(doc, text: str, level: int) -> None:
    para = doc.add_heading(text, level=level)
    for run in para.runs:
        run.font.color.rgb = NAVY if level == 1 else RGBColor(0x2C, 0x52, 0x82)
        run.font.name = "Calibri"
    para.paragraph_format.space_before = Pt(18 if level == 1 else 14)
    para.paragraph_format.space_after = Pt(8)


def caption(doc, text: str) -> None:
    para = doc.add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.paragraph_format.space_before = Pt(4)
    para.paragraph_format.space_after = Pt(14)
    run = para.add_run(text)
    set_run_font(run, size=9, italic=True, color=MUTED)


def picture(doc, filename: str, cap: str) -> None:
    path = IMAGES / filename
    para = doc.add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.paragraph_format.space_before = Pt(10)
    para.paragraph_format.space_after = Pt(0)
    run = para.add_run()
    run.add_picture(str(path), width=Inches(6.1))
    caption(doc, cap)


def bullet(doc, text: str, numbered: bool = False) -> None:
    style = "List Number" if numbered else "List Bullet"
    para = doc.add_paragraph(style=style)
    para.paragraph_format.space_after = Pt(4)
    para.paragraph_format.line_spacing = 1.15
    # clear default run if any
    if para.runs:
        para.runs[0].text = ""
    add_mixed(para, text)


def hrule_note(doc, label: str, body: str) -> None:
    para = doc.add_paragraph()
    para.paragraph_format.space_after = Pt(8)
    para.paragraph_format.space_before = Pt(4)
    run = para.add_run(label + " ")
    set_run_font(run, size=11, bold=True, color=NAVY)
    add_mixed(para, body)


def add_hyperlink_paragraph_parts(doc, before: str, link_text: str, url: str, after: str):
    para = doc.add_paragraph()
    para.paragraph_format.space_after = Pt(10)
    para.paragraph_format.line_spacing = 1.15
    add_mixed(para, before)
    add_hyperlink(para, link_text, url)
    add_mixed(para, after)
    return para


def set_narrow_margins(doc) -> None:
    for section in doc.sections:
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)
        section.left_margin = Cm(2.2)
        section.right_margin = Cm(2.2)
        section.top_margin = Cm(2.0)
        section.bottom_margin = Cm(2.0)


def prevent_widow(paragraph) -> None:
    pPr = paragraph._p.get_or_add_pPr()
    widow = OxmlElement("w:widowControl")
    widow.set(qn("w:val"), "true")
    pPr.append(widow)


def build() -> Path:
    doc = Document()
    set_narrow_margins(doc)

    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)
    style.font.color.rgb = BODY
    style.paragraph_format.line_spacing = 1.15

    # Title
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.LEFT
    title.paragraph_format.space_after = Pt(4)
    run = title.add_run("How Europe’s Weekend Flights Are Actually Built — and Who They’re For")
    set_run_font(run, size=22, bold=True, color=NAVY)

    byline = doc.add_paragraph()
    byline.paragraph_format.space_after = Pt(2)
    run = byline.add_run("Guest post  ·  Jan Sramek  ·  euroweekender.com")
    set_run_font(run, size=11, italic=True, color=MUTED)

    meta = doc.add_paragraph()
    meta.paragraph_format.space_after = Pt(14)
    run = meta.add_run(
        "Suggested title: European Weekend Flights: Types, Origins, and Who Uses Them"
    )
    set_run_font(run, size=9, color=MUTED)

    heading(doc, "Introduction: what the numbers actually say", 1)

    p(
        doc,
        "I did not start looking at weekend flights because a report told me to. I started because I kept missing them. Open a generic searcher on a Wednesday night, type a city, and you get a wall of Tuesday departures and 11-day holidays. The cheap seats that leave after work on Friday sit three screens down, if they show up at all.",
    )

    para = doc.add_paragraph()
    para.paragraph_format.space_after = Pt(10)
    para.paragraph_format.line_spacing = 1.15
    add_mixed(
        para,
        "The statistics, once I bothered to check them, made that frustration look less personal. According to ",
    )
    add_hyperlink(
        para,
        "Eurostat tourism statistics",
        "https://ec.europa.eu/eurostat/statistics-explained/index.php?title=Tourism_statistics",
    )
    add_mixed(
        para,
        ", EU residents aged 15 and over made about **1.2 billion overnight trips in 2024**. More than half of those trips — **56.3%** — lasted **1 to 3 nights**. That is not a niche. That is the default European holiday: a short break, often at home in the country, sometimes across a border.",
    )

    p(
        doc,
        "A few other figures from the same research are worth keeping in your head before the rest of this piece:",
        space_after=6,
    )
    bullet(doc, "**89.7%** of those trips were personal, not professional.")
    bullet(
        doc,
        "Average spend sat around **€518 per person per trip**, but short foreign trips cost more **per night** (Eurostat puts that near **€224**) than long domestic ones. You pay for density: two hotel nights, two airport runs, one city.",
    )
    bullet(
        doc,
        "In 2025, nights in EU tourist accommodation hit a record **3.08 billion**. Platform stays (Airbnb, Booking, Expedia) added another jump: **951.6 million** short-stay nights, **+11.4%** on 2024.",
    )

    p(
        doc,
        "So the “product” this article is about is not a gadget. It is a short-haul seat, timed to a working week, sold into a market that already lives on 1-to-3-night trips. Airlines manufacture that seat. Airports host it. Search tools either help you find it on a Friday evening or they bury it.",
        space_before=8,
    )
    p(
        doc,
        "If you want the practical version of this without the industry map, that is the job I gave euroweekender.com: Friday evening out, Sunday back, or a same-day Saturday hop. The rest of this article is the research and the caveats behind that habit.",
    )

    heading(doc, "Key takeaways", 1)
    takeaways = [
        "**Most European trips are already weekend-shaped.** 56% last three nights or fewer. Tools built for week-long holidays are a poor fit.",
        "**There is more than one “weekend flight.”** Fri–Sun after work, Thu–Sun long weekends, same-day Saturday returns, and last-minute leftover seats behave differently on price and risk.",
        "**The cheap ones are produced at secondary airports**, not only at national flagship hubs. Dublin, Luton, Budapest, Stansted, Charleroi, Bergamo, and similar bases are where low-cost capacity is scheduled.",
        "**Hospitality, OTAs, airports, and “bleisure” travel** all feed off the same 48-hour window. If Friday night inventory disappears, Saturday hotel demand in the destination city usually follows.",
        "**A €29 fare is not the trip.** Bags, airport buses, and a Sunday evening delay can cost more than the ticket. EU261 still applies on qualifying EU flights; read the operating carrier, not the logo on the search result.",
        "**Evening filters matter more than people think.** A 16:40 Friday departure from a city you can reach after work is a different product from a 09:10 Friday that burns a vacation day.",
        "**I would not book the first calendar cell I like.** I compare two or three weekends, then check the return landing time against Monday morning. That one habit has saved me more money than any “secret” airline.",
    ]
    for t in takeaways:
        bullet(doc, t, numbered=True)

    heading(doc, "The major types (they are not the same product)", 1)
    p(
        doc,
        "People say “weekend flight” the way they say “phone charger.” Fine until you plug the wrong one in.",
    )

    heading(doc, "1. The after-work city break (Fri evening → Sun)", 2)
    p(
        doc,
        "This is the one I built around. Outbound after 17:00 on Friday, full Saturday on the ground, return Sunday afternoon or evening. You spend zero vacation days. You also accept a short Friday night and a slightly ruined Sunday.",
    )
    p(
        doc,
        "It only works on routes with late Friday frequency. Prague–Rome, Vienna–Barcelona, Berlin–London, London–Amsterdam: these corridors usually have it. A pretty island with two flights a week often does not.",
    )

    heading(doc, "2. The long weekend (Thu–Sun or Fri–Mon)", 2)
    p(
        doc,
        "You burn one day of leave and buy a whole extra night. For concerts, weddings, or any city where Saturday museums are a scrum, this is the grown-up version. Fares are not always higher. Sometimes Thursday is the dump day for a fare sale. Sometimes it is worse because everyone else had the same idea.",
    )

    heading(doc, "3. The same-day return (Sat or Sun, morning out, evening back)", 2)
    p(
        doc,
        "No hotel. No toothbrush debate. You need a route under roughly two hours, a morning wave out, and an evening wave back. Think Berlin–Amsterdam, Milan–Paris, or similar hops — not a connection through a third country. If the inbound lands at 22:10 and your last train is 22:02, the “saving” on the hotel is a taxi and a bad mood.",
    )

    heading(doc, "4. The leftover seat (booked Tuesday for this Friday)", 2)
    p(
        doc,
        "Low-cost carriers would rather fill a Friday night than fly it empty. When they discount late, you get genuine bargains and genuine chaos: sold-out cabin bags, no adjacent seats, a 06:00 bus to a secondary airport. I treat these as bonus trips, not as a planning method.",
    )

    heading(doc, "5. The network-carrier weekend", 2)
    p(
        doc,
        "Lufthansa, IAG, Air France–KLM and the rest still sell Friday–Sunday. You pay more, you often fly a real hub, and you have a human at a desk if the aircraft goes tech. For a couple travelling with a child, or anyone who cannot absorb a missed connection on Sunday night, this is not snobbery. It is insurance.",
    )

    picture(
        doc,
        "friday-evening-departure.png",
        "Friday evening at a mid-size European airport — the actual “factory floor” of the after-work city break.",
    )

    heading(doc, "Where they are manufactured, and from which locations", 1)
    p(
        doc,
        "A weekend flight is assembled the same way a cheap kettle is: in places with cheap land, long operating hours, and a workforce scheduled around peaks.",
    )
    p(doc, "**Airline headquarters (who designs the fare):**", space_after=6)

    table = doc.add_table(rows=5, cols=3)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    headers = ["Airline", "Home base", "What they are good at on a weekend"]
    rows = [
        [
            "Ryanair",
            "Swords, Co. Dublin, Ireland",
            "Density. FY25 they carried 200.2 million passengers from 93 bases in 37 countries. Stansted, Dublin, Charleroi, Bergamo are the loud ones.",
        ],
        [
            "easyJet",
            "London Luton, United Kingdom",
            "Primary-ish airports (Gatwick, Geneva, Milan Malpensa) and a slightly less hostile baggage culture.",
        ],
        [
            "Wizz Air",
            "Budapest, Hungary",
            "Central and Eastern Europe, plus Luton. Useful if you live east of Vienna and the flag carrier wants three times the money.",
        ],
        [
            "Flag carriers",
            "Frankfurt, Paris CDG, Amsterdam, Madrid, Rome Fiumicino",
            "Timed banks. Better if you need a connection or a disruption desk.",
        ],
    ]
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = ""
        shade_cell(cell, "1A365D")
        set_cell_borders(cell)
        para = cell.paragraphs[0]
        run = para.add_run(h)
        set_run_font(run, size=10, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF))
    for r, row in enumerate(rows, start=1):
        fill = "F7F9FC" if r % 2 else "FFFFFF"
        for c, val in enumerate(row):
            cell = table.rows[r].cells[c]
            cell.text = ""
            shade_cell(cell, fill)
            set_cell_borders(cell)
            para = cell.paragraphs[0]
            run = para.add_run(val)
            set_run_font(run, size=9, bold=(c == 0), color=BODY)

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_after = Pt(8)

    p(doc, "**Airports where the cheap Friday night is actually made:**", space_after=6)
    p(
        doc,
        "The interesting part is not Heathrow. It is **Stansted, Charleroi, Bergamo (Orio al Serio), Beauvais, Memmingen, Modlin, Ciampino, Bratislava** sitting next to Vienna. These fields take the evening wave, keep costs down, and dump you onto a bus. The city you “flew to” may be 45–90 minutes away. Budget that time on both ends or your Saturday morning vanishes.",
    )
    p(
        doc,
        "I live in the Prague catchment. From PRG you can honestly do Rome, Barcelona, Milan, or London in a weekend. From VIE, the same list plus a slightly different set of Wizz and Ryanair toys. From BER, London and Barcelona still print. That is not a slogan. It is what short-haul frequency looks like in this part of the map.",
    )

    picture(
        doc,
        "secondary-airport-apron.png",
        "A remote stand at a secondary airport. This is where a lot of “Rome for €39” actually happens — not at the flagship terminal with the designer coffee.",
    )

    heading(doc, "Industries targeted", 1)
    p(
        doc,
        "Weekend inventory is not aimed at “travelers” as a blob. Different buyers pull on the same Friday night seat.",
    )
    hrule_note(
        doc,
        "City tourism and hotels.",
        "A Fri–Sun arrival is two paid nights, not seven. Hotels in Barcelona, Rome, Amsterdam, and Prague have built weekend rate fences around this. If your outbound slips to Saturday morning, the hotel does not care about your meeting that ran long.",
    )
    hrule_note(
        doc,
        "Short-stay platforms.",
        "Eurostat’s 2025 platform-nights spike is the other bed in this story. A two-night apartment is often cheaper than a hotel for two people — until the check-in window is 16:00 and your flight lands 23:10 Friday.",
    )
    hrule_note(
        doc,
        "Airports and ground transport.",
        "Secondary airports sell parking, buses, and “only 90 minutes to the city.” Factor the bus. I have “saved” €20 on the fare and spent €38 on a taxi because the last airport bus did not match the last inbound.",
    )
    hrule_note(
        doc,
        "Online travel agencies.",
        "Kiwi, Booking’s flight arm, and the airline sites themselves all harvest the same GDS/LCC feeds. The difference is protection, support, and whether a self-transfer is hiding in the itinerary. I book the ticket on the partner checkout, never on a random card form.",
    )
    hrule_note(
        doc,
        "Events, sport, and concerts.",
        "One night in a city with a Saturday fixture will destroy a fare calendar. If you are flying for a gig, buy the seat first, then the hotel. The reverse order is how people end up on a 05:55 outbound.",
    )
    hrule_note(
        doc,
        "Bleisure / remote-friendly jobs.",
        "A Thursday exit after a client workshop, laptop in the cabin bag, Slack on Sunday night from a different timezone. This group will pay for Wi-Fi and a reliable inbound more than they will haggle over €15.",
    )

    picture(
        doc,
        "saturday-city-square.png",
        "The demand side: Saturday morning in a city you reached after work. Hotels, cafes, and museums are the real customers of that Friday night aircraft.",
    )

    heading(doc, "Review: what works, what is theatre", 1)
    p(
        doc,
        "I will be blunt, because “review” sections that only smile are useless.",
    )
    hrule_note(
        doc,
        "Low-cost carriers",
        "are excellent at manufacturing a price. They are average at manufacturing a Sunday night that still gets you home. If you can travel with a small backpack, reach a secondary airport without a meltdown, and live with a 2-hour delay, Ryanair/Wizz/easyJet are the correct tool. If you cannot, stop comparing the headline fare to Lufthansa. You are comparing two different objects.",
    )
    hrule_note(
        doc,
        "Airline websites",
        "are the cleanest contract: you know who operates the flight. They are also where Friday-after-17:00 filters are usually terrible.",
    )
    hrule_note(
        doc,
        "Meta-search + OTA",
        "(Kiwi and similar) is how I actually pay. You see mixed inventory, sometimes a self-connect, sometimes a protected fare. Read whether both legs are on one ticket. A cheap Sunday inbound on a separate ticket is not a weekend product. It is two one-ways with a hole in the middle.",
    )
    hrule_note(
        doc,
        "euroweekender.com",
        "is the filter I got tired of not having: round-trip weekends from airports I actually use, evening outbound, same-day Saturday/Sunday trips, and a calendar when I already know the city and only need the cheapest weekend. Booking still happens on Kiwi.com. I do not take your card. I also do not pretend a crawler is a crystal ball — fares move, and the partner page is the contract.",
    )
    p(
        doc,
        "What I would not review as “smart”: screenshots of €12 fares with no bags, no airport, and no return time. That content farms clicks. It does not get you home on Sunday.",
    )

    picture(
        doc,
        "same-day-city-pause.png",
        "Same-day trips look romantic until you map the last inbound against the last train. I only book these on routes I already know.",
    )

    heading(doc, "Questions people actually ask", 1)

    faqs = [
        (
            "Do I need vacation days for a European city break?",
            "Often no. A Friday evening outbound and a Sunday return uses the weekend you already have. You need a route with late Friday frequency. Islands and once-weekly leisure routes usually fail this test.",
        ),
        (
            "Why is the small airport cheaper?",
            "Lower landing fees, fewer delays from hub congestion, and aircraft that sit overnight where the crew is based. You pay in bus time.",
        ),
        (
            "Are same-day flights a gimmick?",
            "On 60–90 minute hops with a morning and evening bank, they are real. On anything that needs a connection, they are a way to collect denied-boarding stories.",
        ),
        (
            "Is a €29 ticket a trap?",
            "Sometimes. Cabin bags, seat selection, and an airport 70 km from the city can triple it. Sometimes it is just a seat they needed to fill. Add the extras before you boast.",
        ),
        (
            "What happens if Sunday is cancelled?",
            "On qualifying flights, EU/UK passenger-rights rules on the operating carrier still exist — delay care, rerouting, and in some cases compensation. A separate-ticket self-transfer can dump you into a gap where nobody owns the miss. Check who operates each leg.",
        ),
        (
            "Should I book the hotel first?",
            "Only if the hotel is rarer than the flight (a specific Saturday event). Otherwise fly first. Weekend rooms are easier to move than a sold-out Friday night 737.",
        ),
    ]
    for q, a in faqs:
        qp = doc.add_paragraph()
        qp.paragraph_format.space_before = Pt(8)
        qp.paragraph_format.space_after = Pt(2)
        run = qp.add_run(q)
        set_run_font(run, size=11, bold=True, color=NAVY)
        p(doc, a, space_after=6)

    heading(doc, "Quality and compliance considerations", 1)
    p(doc, "Cheap is not the same as non-compliant. A few rules I actually use:")
    hrule_note(
        doc,
        "Know the operating carrier.",
        "Your rights follow the airline that flies the aircraft, and the route, more than the website that took the money. Regulation **(EC) 261/2004** (and the UK version after Brexit, for flights that still fall under it) covers long delays, cancellations, and denied boarding on qualifying services. The Commission publishes the plain-language version under Your Europe → air passenger rights. Search that title on europa.eu before you argue with a gate agent; the blog comment section will not pay for a hotel.",
    )
    hrule_note(
        doc,
        "One ticket versus two.",
        "A single booking with a protected connection is a different legal object from two cheap one-ways. I do not do self-transfers on a Sunday inbound unless I can absorb buying a new last-minute seat.",
    )
    hrule_note(
        doc,
        "APD, security taxes, and city tourist taxes",
        "are not a “gotcha.” They are on the receipt. Destination city taxes in places like Amsterdam or Paris are paid at the hotel, not at the airline.",
    )
    hrule_note(
        doc,
        "GDPR and the booking form.",
        "Put payment details on the known OTA or airline checkout. I would not type a card into a lookalike domain because the fare was €4 lower.",
    )
    hrule_note(
        doc,
        "Accessibility and family rules",
        "are where LCCs quietly get expensive: extra seats, assistance lead times, infant paperwork. If that is your trip, price the flag carrier before you fall in love with a secondary-airport departure at 21:50.",
    )
    hrule_note(
        doc,
        "Schedule change mail.",
        "Low-cost carriers will move a Friday 18:10 to a Friday 09:40 and still call it the same booking. Read those emails. A 09:40 Friday is a vacation day.",
    )

    picture(
        doc,
        "evening-boarding-gate.png",
        "Sunday night at the gate. This is where delay care and rerouting stop being a blog topic and start being your Monday morning.",
    )

    heading(doc, "My own experience", 1)
    p(
        doc,
        "I built a weekend-flight searcher because I was tired of doing this by hand from Prague: five tabs, a mental filter for “after 17:00,” and a calendar that still showed me Tuesday. The first versions were ugly. They were also the first time I saw, in one list, that next Friday to Milan was silly money and the Friday after that was not.",
    )
    p(
        doc,
        "What I still do, every time, and what no tool fully replaces:",
    )
    p(
        doc,
        "I pick **two departure airports** if I can reach both (for me that is often Prague plus a look at Vienna or Bratislava). I scan **several weekends**, not one. I turn on **evening outbound** when I cannot leave work. I look at the **return landing time** before I look at the cafe I will Instagram. I add **cabin bag and airport bus** before I tell anyone the price.",
    )
    p(
        doc,
        "The trips that stuck were not the cheapest cells on the grid. They were the ones where I landed Friday still human, walked a city on Saturday without a suitcase, and did not gamble Sunday on a self-transfer. That sounds dull. It is also why I still fly this way.",
    )

    para = doc.add_paragraph()
    para.paragraph_format.space_after = Pt(10)
    para.paragraph_format.line_spacing = 1.15
    add_mixed(para, "If you want the same starting point I use, the live board is ")
    add_hyperlink(para, "cheap weekend flights across Europe", "https://euroweekender.com/en/")
    add_mixed(
        para,
        ". Compare it with the airline site before you pay. The partner checkout is the contract. Everything above is the map.",
    )

    doc.add_page_break()
    heading(doc, "Contributor details", 1)
    p(doc, "**Name:** Jan Sramek", space_after=4, first_line=False)
    p(doc, "**Title:** Founder, euroweekender.com", space_after=4)
    p(doc, "**Website:** https://euroweekender.com", space_after=4)
    p(doc, "**Email:** hello@euroweekender.com", space_after=4)
    p(
        doc,
        "**Photo:** attach your own headshot. Do not use an AI-generated face.",
        space_after=10,
    )

    heading(doc, "Bio (under 130 words)", 2)
    p(
        doc,
        "Jan Sramek runs euroweekender.com, a search tool for cheap European weekend flights and same-day city trips. He is based in the Czech Republic and spends an unreasonable number of Friday evenings testing the same pattern the site is built around: leave after work, come back Sunday, no vacation days. He started the project after too many nights on generic flight searchers that buried after-work departures under mid-week leisure fares. He writes about short-haul travel, secondary airports, and the unglamorous bits — bags, buses, and what EU261 actually does when Sunday goes wrong. When he is not staring at price calendars from Prague, Vienna, or Berlin, he is usually in a city with a cabin bag and a return that still lands before Monday.",
    )

    heading(doc, "Links in this article (two dofollow outbounds)", 2)
    bullet(
        doc,
        "Eurostat tourism statistics — https://ec.europa.eu/eurostat/statistics-explained/index.php?title=Tourism_statistics",
    )
    bullet(doc, "cheap weekend flights across Europe — https://euroweekender.com/en/")

    footer_note = doc.add_paragraph()
    footer_note.paragraph_format.space_before = Pt(16)
    run = footer_note.add_run(
        "Rewrite the opening and “My own experience” with a real trip before you submit. The publisher asked not to send fully AI-written copy."
    )
    set_run_font(run, size=9, italic=True, color=MUTED)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT))
    return OUT


if __name__ == "__main__":
    path = build()
    print(path)
    print(path.stat().st_size)
