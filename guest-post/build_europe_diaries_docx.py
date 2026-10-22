"""Build Europe Diaries Travellers' Tales draft as .docx with photos."""

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent
IMAGES = ROOT / "europe-diaries-images"
OUT = Path.home() / "Downloads" / "Europe-Diaries-Weekend-Tips.docx"

NAVY = RGBColor(0x1A, 0x36, 0x5D)
BODY = RGBColor(0x2A, 0x2A, 0x2A)
MUTED = RGBColor(0x66, 0x66, 0x66)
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


def p(doc, text: str, *, space_after=9, space_before=0, italic=False, size=11, color=BODY):
    para = doc.add_paragraph()
    pf = para.paragraph_format
    pf.space_after = Pt(space_after)
    pf.space_before = Pt(space_before)
    pf.line_spacing = 1.2
    run = para.add_run(text)
    set_run_font(run, size=size, italic=italic, color=color)
    return para


def p_with_link(doc, before: str, link_text: str, url: str, after: str):
    para = doc.add_paragraph()
    pf = para.paragraph_format
    pf.space_after = Pt(9)
    pf.line_spacing = 1.2
    if before:
        r1 = para.add_run(before)
        set_run_font(r1)
    add_hyperlink(para, link_text, url)
    if after:
        r2 = para.add_run(after)
        set_run_font(r2)
    return para


def heading(doc, text: str) -> None:
    para = doc.add_heading(text, level=1)
    for run in para.runs:
        run.font.color.rgb = NAVY
        run.font.name = "Calibri"
        run.font.size = Pt(16)
    para.paragraph_format.space_before = Pt(14)
    para.paragraph_format.space_after = Pt(6)


def picture(doc, filename: str, cap: str) -> None:
    path = IMAGES / filename
    if not path.exists() or path.stat().st_size < 5000:
        p(doc, f"[Missing image: {filename}]", italic=True, color=MUTED)
        return
    para = doc.add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.paragraph_format.space_before = Pt(10)
    para.paragraph_format.space_after = Pt(2)
    run = para.add_run()
    run.add_picture(str(path), width=Inches(5.6))
    cap_p = doc.add_paragraph()
    cap_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap_p.paragraph_format.space_after = Pt(12)
    r = cap_p.add_run(cap)
    set_run_font(r, size=9, italic=True, color=MUTED)


def build() -> Path:
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Cm(2.2)
    section.bottom_margin = Cm(2.2)
    section.left_margin = Cm(2.3)
    section.right_margin = Cm(2.3)

    title = doc.add_paragraph()
    tr = title.add_run("Short European breaks without waiting for August")
    set_run_font(tr, size=22, bold=True, color=NAVY)
    title.paragraph_format.space_after = Pt(2)

    sub = doc.add_paragraph()
    sr = sub.add_run(
        "A few habits that keep a long weekend from evaporating — and where I’d look as winter shows up"
    )
    set_run_font(sr, size=12, italic=True, color=MUTED)
    sub.paragraph_format.space_after = Pt(14)

    p(
        doc,
        "I used to think Europe only counted if you booked two weeks in August and came back with a whole "
        "personality change. Most years I didn’t even manage that. Ordinary weeks just… ended. Tired evenings. "
        "A fridge. Next Monday already sitting there.",
    )
    p(
        doc,
        "Then I started squeezing short trips into the gaps. Sometimes after work on a Thursday. Sometimes a "
        "Saturday morning out and back the same night. Sometimes a longer stretch if the roster allowed. "
        "Not a brand. Just the realisation that the continent is close enough that “proper holiday or nothing” "
        "was a bad rule.",
    )
    p(
        doc,
        "It sounds neat when I write it now. The first times were messy.",
    )

    picture(doc, "01-evening-flight.png", "Outbound — the trip starts at the gate, not in the brochure.")

    p(
        doc,
        "I live in the Prague catchment, so I got used to hunting short-haul fares by hand: five tabs open, "
        "a mental filter for “can I leave after work,” and a calendar that still tried to sell me Tuesday. "
        "One winter I thought I’d been clever with a late inbound into a secondary field. The fare looked good. "
        "The last bus didn’t. Phone at twelve percent. Taxi meter eating whatever I’d “saved” on the ticket. "
        "Quiet ride into town. Not magical quiet — just expensive quiet.",
    )
    p(
        doc,
        "That trip didn’t put me off. It made me annoying about details. Now I usually glance at Vienna or "
        "Bratislava too when Prague looks silly, and I care more about landing time than the Instagram cafe.",
    )

    heading(doc, "Things I check now (the unglamorous list)")

    p(
        doc,
        "I don’t start with a dream list anymore. I start with the shape of the trip — how many useful hours "
        "I’ll actually get on the ground.",
    )
    p(
        doc,
        "Door-to-hotel beats “90 minutes in the air.” Bergamo isn’t Milan. Charleroi isn’t Brussels. "
        "Beauvais is… a whole project. Sometimes Bratislava is kinder than Vienna if the train still exists "
        "when you land. I learned that the boring way.",
    )
    p(
        doc,
        "Outbound gets all the attention. The return morning is the quieter thief. If you’re at a gate at 8:30, "
        "the night before becomes an early night with an alarm and a bad mood. I’d rather keep the last day "
        "until late afternoon and take a slightly worse fare, as long as the inbound meets a train that is real.",
    )
    p(
        doc,
        "If I can steal an extra half-day — leave the evening before a free day, or come back after a morning "
        "elsewhere — the whole thing suddenly has room to breathe. I used to guard annual leave like spending it "
        "on a short break was frivolous. Honestly, one half-day is often the difference between “I flew somewhere” "
        "and “I was somewhere.”",
    )
    p(
        doc,
        "I pack for the metal frame. One bag. No hold luggage unless winter boots refuse to behave as carry-on. "
        "Walking past the carousel still feels like winning a tiny, stupid prize.",
    )
    p(
        doc,
        "And I stopped booking clever rooms forty minutes out of the centre. On a short break that “clever” room "
        "eats a whole day. Now I want something simple near a tram stop I can find half-asleep on arrival. "
        "The nice neighbourhood can wait for a trip that has more days.",
    )

    picture(doc, "02-city-evening.png", "Arrival night — sleep somewhere you can walk from when you’re tired.")

    p_with_link(
        doc,
        "None of this is glamorous, which is partly why I ended up building ",
        "euroweekender.com",
        "https://euroweekender.com/en/",
        " — a free search for short European flight patterns instead of only open-date holidays. "
        "Weekends, longer long-weekends, same-day hops when they exist. I still break my own rules. "
        "The site just helps me see the fares faster. The habits are what stop the trip from evaporating into transfers.",
    )

    heading(doc, "Where I’d look as winter creeps in")

    p(
        doc,
        "Summer gets loud. By late autumn the short breaks start making more sense again — darker earlier, sure, "
        "but cities lean into lights and food and museums, and you don’t feel guilty skipping the beach you weren’t "
        "going to visit anyway.",
    )
    p(
        doc,
        "From this part of the map, these are the shapes I’d quietly watch over the next few months:",
    )
    p(
        doc,
        "Vilnius and Riga, if you want Christmas-market energy without immediately paying Vienna prices. "
        "Compact centres help when daylight is rude.",
    )
    p(
        doc,
        "Bratislava, Kraków, Gdańsk, Budapest — the classics. Kraków and Budapest get busy once Advent posters "
        "appear everywhere, so earlier November dates (or odd midweek shoulders if work allows) feel less "
        "like queue tourism.",
    )
    p(
        doc,
        "Secondary German and Austrian cities: Nuremberg, Leipzig, Graz, Innsbruck. Same mulled-wine smell, "
        "often saner hotel rates than Munich or Vienna, if your airport options line up.",
    )
    p(
        doc,
        "And the southern “not beach, but not frozen” weekends: Lisbon, Porto, Málaga, Seville, Palermo. "
        "You won’t sunbathe. You might still eat outside under a heater, which in December feels like cheating.",
    )
    p(
        doc,
        "I’d be careful with Prague and Vienna on the first weekends of December. They’re still lovely. "
        "They’re also where everyone else had the same idea. If your dates are stuck, look one city over before "
        "you pay the famous-name premium.",
    )

    picture(doc, "03-christmas-market.png", "Winter weekends — lights, food, short daylight. Plan for the dark.")

    p(
        doc,
        "One winter-specific thing I wish someone had told me earlier: check sunset like you check the fare. "
        "In November a museum that closes at four and a street that’s dark by half past five changes the whole plan. "
        "I try to put one outdoor thing in the short daylight, then lean into food and warm rooms without pretending "
        "I’m still on a July itinerary.",
    )
    p(
        doc,
        "I still get it wrong. Wrong airport. Optimistic bus. A last morning that started too early. The useful part "
        "isn’t that I became organised. It’s that I can try again soon. That — more than any packing tip — is what "
        "short European flights gave me. Travel as a habit, not a once-a-year performance.",
    )

    heading(doc, "About the site mentioned")
    p_with_link(
        doc,
        "",
        "euroweekender.com",
        "https://euroweekender.com/en/",
        " is a free tool for finding short European flight deals — weekend patterns, longer long-weekends, "
        "and same-day city trips — without treating every search like a fortnight in August.",
    )

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    local = ROOT / OUT.name
    doc.save(local)
    return OUT


if __name__ == "__main__":
    path = build()
    print(f"Wrote {path}")
    print(f"Also {ROOT / path.name}")
