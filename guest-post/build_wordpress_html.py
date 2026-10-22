"""Export the guest post as Gutenberg HTML for the WordPress editor."""

from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
IMAGES = ROOT / "images"
OUT_DIR = Path.home() / "Downloads" / "European-Weekend-Flights-WordPress"
OUT_HTML = OUT_DIR / "wordpress-post.html"
OUT_NOTE = Path.home() / "Downloads" / "European-Weekend-Flights-WordPress.html"

EUROSTAT = "https://ec.europa.eu/eurostat/statistics-explained/index.php?title=Tourism_statistics"
EW = "https://euroweekender.com/en/"

IMG = {
    "friday": "friday-evening-departure.png",
    "apron": "secondary-airport-apron.png",
    "square": "saturday-city-square.png",
    "pause": "same-day-city-pause.png",
    "gate": "evening-boarding-gate.png",
}


def p(text: str) -> str:
    return f"<!-- wp:paragraph -->\n<p>{text}</p>\n<!-- /wp:paragraph -->\n"


def h2(text: str) -> str:
    return f'<!-- wp:heading -->\n<h2 class="wp-block-heading">{text}</h2>\n<!-- /wp:heading -->\n'


def h3(text: str) -> str:
    return f'<!-- wp:heading {{"level":3}} -->\n<h3 class="wp-block-heading">{text}</h3>\n<!-- /wp:heading -->\n'


def li_items(items: list[str], ordered: bool = False) -> str:
    tag = "ol" if ordered else "ul"
    ordered_attr = ' {"ordered":true}' if ordered else ""
    inner = "\n".join(f"<li>{item}</li>" for item in items)
    return (
        f"<!-- wp:list{ordered_attr} -->\n"
        f"<{tag} class=\"wp-block-list\">\n{inner}\n</{tag}>\n"
        f"<!-- /wp:list -->\n"
    )


def image(filename: str, alt: str, caption: str) -> str:
    return (
        "<!-- wp:image {\"sizeSlug\":\"large\",\"linkDestination\":\"none\"} -->\n"
        f'<figure class="wp-block-image size-large">'
        f'<img src="{filename}" alt="{alt}"/>'
        f"<figcaption class=\"wp-element-caption\">{caption}</figcaption>"
        f"</figure>\n"
        "<!-- /wp:image -->\n"
    )


def a(text: str, href: str, *, new_tab: bool = True) -> str:
    if new_tab:
        return f'<a href="{href}" target="_blank" rel="noopener">{text}</a>'
    return f'<a href="{href}">{text}</a>'


def build_html() -> str:
    blocks: list[str] = []

    blocks.append(h2("Introduction: what the numbers actually say"))
    blocks.append(
        p(
            "I did not start looking at weekend flights because a report told me to. I started because I kept missing them. Open a generic searcher on a Wednesday night, type a city, and you get a wall of Tuesday departures and 11-day holidays. The cheap seats that leave after work on Friday sit three screens down, if they show up at all."
        )
    )
    blocks.append(
        p(
            "The statistics, once I bothered to check them, made that frustration look less personal. According to "
            + a("Eurostat tourism statistics", EUROSTAT)
            + ", EU residents aged 15 and over made about <strong>1.2 billion overnight trips in 2024</strong>. More than half of those trips — <strong>56.3%</strong> — lasted <strong>1 to 3 nights</strong>. That is not a niche. That is the default European holiday: a short break, often at home in the country, sometimes across a border."
        )
    )
    blocks.append(
        p(
            "A few other figures from the same research are worth keeping in your head before the rest of this piece:"
        )
    )
    blocks.append(
        li_items(
            [
                "<strong>89.7%</strong> of those trips were personal, not professional.",
                "Average spend sat around <strong>€518 per person per trip</strong>, but short foreign trips cost more <strong>per night</strong> (Eurostat puts that near <strong>€224</strong>) than long domestic ones. You pay for density: two hotel nights, two airport runs, one city.",
                "In 2025, nights in EU tourist accommodation hit a record <strong>3.08 billion</strong>. Platform stays (Airbnb, Booking, Expedia) added another jump: <strong>951.6 million</strong> short-stay nights, <strong>+11.4%</strong> on 2024.",
            ]
        )
    )
    blocks.append(
        p(
            "So the “product” this article is about is not a gadget. It is a short-haul seat, timed to a working week, sold into a market that already lives on 1-to-3-night trips. Airlines manufacture that seat. Airports host it. Search tools either help you find it on a Friday evening or they bury it."
        )
    )
    blocks.append(
        p(
            "If you want the practical version of this without the industry map, that is the job I gave euroweekender.com: Friday evening out, Sunday back, or a same-day Saturday hop. The rest of this article is the research and the caveats behind that habit."
        )
    )

    blocks.append(h2("Key takeaways"))
    blocks.append(
        li_items(
            [
                "<strong>Most European trips are already weekend-shaped.</strong> 56% last three nights or fewer. Tools built for week-long holidays are a poor fit.",
                "<strong>There is more than one “weekend flight.”</strong> Fri–Sun after work, Thu–Sun long weekends, same-day Saturday returns, and last-minute leftover seats behave differently on price and risk.",
                "<strong>The cheap ones are produced at secondary airports</strong>, not only at national flagship hubs. Dublin, Luton, Budapest, Stansted, Charleroi, Bergamo, and similar bases are where low-cost capacity is scheduled.",
                "<strong>Hospitality, OTAs, airports, and “bleisure” travel</strong> all feed off the same 48-hour window. If Friday night inventory disappears, Saturday hotel demand in the destination city usually follows.",
                "<strong>A €29 fare is not the trip.</strong> Bags, airport buses, and a Sunday evening delay can cost more than the ticket. EU261 still applies on qualifying EU flights; read the operating carrier, not the logo on the search result.",
                "<strong>Evening filters matter more than people think.</strong> A 16:40 Friday departure from a city you can reach after work is a different product from a 09:10 Friday that burns a vacation day.",
                "<strong>I would not book the first calendar cell I like.</strong> I compare two or three weekends, then check the return landing time against Monday morning. That one habit has saved me more money than any “secret” airline.",
            ],
            ordered=True,
        )
    )

    blocks.append(h2("The major types (they are not the same product)"))
    blocks.append(
        p(
            "People say “weekend flight” the way they say “phone charger.” Fine until you plug the wrong one in."
        )
    )
    blocks.append(h3("1. The after-work city break (Fri evening → Sun)"))
    blocks.append(
        p(
            "This is the one I built around. Outbound after 17:00 on Friday, full Saturday on the ground, return Sunday afternoon or evening. You spend zero vacation days. You also accept a short Friday night and a slightly ruined Sunday."
        )
    )
    blocks.append(
        p(
            "It only works on routes with late Friday frequency. Prague–Rome, Vienna–Barcelona, Berlin–London, London–Amsterdam: these corridors usually have it. A pretty island with two flights a week often does not."
        )
    )
    blocks.append(h3("2. The long weekend (Thu–Sun or Fri–Mon)"))
    blocks.append(
        p(
            "You burn one day of leave and buy a whole extra night. For concerts, weddings, or any city where Saturday museums are a scrum, this is the grown-up version. Fares are not always higher. Sometimes Thursday is the dump day for a fare sale. Sometimes it is worse because everyone else had the same idea."
        )
    )
    blocks.append(h3("3. The same-day return (Sat or Sun, morning out, evening back)"))
    blocks.append(
        p(
            "No hotel. No toothbrush debate. You need a route under roughly two hours, a morning wave out, and an evening wave back. Think Berlin–Amsterdam, Milan–Paris, or similar hops — not a connection through a third country. If the inbound lands at 22:10 and your last train is 22:02, the “saving” on the hotel is a taxi and a bad mood."
        )
    )
    blocks.append(h3("4. The leftover seat (booked Tuesday for this Friday)"))
    blocks.append(
        p(
            "Low-cost carriers would rather fill a Friday night than fly it empty. When they discount late, you get genuine bargains and genuine chaos: sold-out cabin bags, no adjacent seats, a 06:00 bus to a secondary airport. I treat these as bonus trips, not as a planning method."
        )
    )
    blocks.append(h3("5. The network-carrier weekend"))
    blocks.append(
        p(
            "Lufthansa, IAG, Air France–KLM and the rest still sell Friday–Sunday. You pay more, you often fly a real hub, and you have a human at a desk if the aircraft goes tech. For a couple travelling with a child, or anyone who cannot absorb a missed connection on Sunday night, this is not snobbery. It is insurance."
        )
    )
    blocks.append(
        image(
            IMG["friday"],
            "Travellers with weekend bags walking toward a dusk departure at a European airport",
            "Friday evening at a mid-size European airport — the actual “factory floor” of the after-work city break.",
        )
    )

    blocks.append(h2("Where they are manufactured, and from which locations"))
    blocks.append(
        p(
            "A weekend flight is assembled the same way a cheap kettle is: in places with cheap land, long operating hours, and a workforce scheduled around peaks."
        )
    )
    blocks.append(p("<strong>Airline headquarters (who designs the fare):</strong>"))
    blocks.append(
        """<!-- wp:table -->
<figure class="wp-block-table"><table class="has-fixed-layout"><thead><tr><th>Airline</th><th>Home base</th><th>What they are good at on a weekend</th></tr></thead><tbody><tr><td>Ryanair</td><td>Swords, Co. Dublin, Ireland</td><td>Density. FY25 they carried <strong>200.2 million</strong> passengers from <strong>93 bases</strong> in <strong>37 countries</strong>. Stansted, Dublin, Charleroi, Bergamo are the loud ones.</td></tr><tr><td>easyJet</td><td>London Luton, United Kingdom</td><td>Primary-ish airports (Gatwick, Geneva, Milan Malpensa) and a slightly less hostile baggage culture.</td></tr><tr><td>Wizz Air</td><td>Budapest, Hungary</td><td>Central and Eastern Europe, plus Luton. Useful if you live east of Vienna and the flag carrier wants three times the money.</td></tr><tr><td>Flag carriers</td><td>Frankfurt, Paris CDG, Amsterdam, Madrid, Rome Fiumicino</td><td>Timed banks. Better if you need a connection or a disruption desk.</td></tr></tbody></table></figure>
<!-- /wp:table -->
"""
    )
    blocks.append(p("<strong>Airports where the cheap Friday night is actually made:</strong>"))
    blocks.append(
        p(
            "The interesting part is not Heathrow. It is <strong>Stansted, Charleroi, Bergamo (Orio al Serio), Beauvais, Memmingen, Modlin, Ciampino, Bratislava</strong> sitting next to Vienna. These fields take the evening wave, keep costs down, and "
            + a(
                "dump you onto a bus",
                "https://freeguestposts.com/choose-the-right-transfer-from-geneva-airport/",
                new_tab=False,
            )
            + ". The city you “flew to” may be 45–90 minutes away. Budget that time on both ends or your Saturday morning vanishes."
        )
    )
    blocks.append(
        p(
            "I live in the Prague catchment. From PRG you can honestly do Rome, Barcelona, Milan, or London in a weekend. From VIE, the same list plus a slightly different set of Wizz and Ryanair toys. From BER, London and Barcelona still print. That is not a slogan. It is what short-haul frequency looks like in this part of the map."
        )
    )
    blocks.append(
        image(
            IMG["apron"],
            "White narrow-body aircraft at a remote stand at a secondary European airport",
            "A remote stand at a secondary airport. This is where a lot of “Rome for €39” actually happens — not at the flagship terminal with the designer coffee.",
        )
    )

    blocks.append(h2("Industries targeted"))
    blocks.append(
        p(
            "Weekend inventory is not aimed at “travelers” as a blob. Different buyers pull on the same Friday night seat."
        )
    )
    blocks.append(
        p(
            "<strong>City tourism and hotels.</strong> A Fri–Sun arrival is two paid nights, not seven. Hotels in Barcelona, Rome, Amsterdam, and Prague have built weekend rate fences around this. If your outbound slips to Saturday morning, the hotel does not care about your meeting that ran long."
        )
    )
    blocks.append(
        p(
            "<strong>Short-stay platforms.</strong> Eurostat’s 2025 platform-nights spike is the other bed in this story. A two-night apartment is often cheaper than a hotel for two people — until the check-in window is 16:00 and your flight lands 23:10 Friday."
        )
    )
    blocks.append(
        p(
            "<strong>Airports and ground transport.</strong> Secondary airports sell parking, buses, and “only 90 minutes to the city.” Factor the bus. I have “saved” €20 on the fare and "
            + a(
                "spent €38 on a taxi",
                "https://freeguestposts.com/private-transfers-in-geneva-ultimate-guide-luxury-travel/",
                new_tab=False,
            )
            + " because the last airport bus did not match the last inbound."
        )
    )
    blocks.append(
        p(
            "<strong>Online travel agencies.</strong> Kiwi, Booking’s flight arm, and the airline sites themselves all harvest the same GDS/LCC feeds. The difference is protection, support, and whether a self-transfer is hiding in the itinerary. I book the ticket on the partner checkout, never on a random card form."
        )
    )
    blocks.append(
        p(
            "<strong>Events, sport, and concerts.</strong> One night in a city with a Saturday fixture will destroy a fare calendar. If you are flying for a gig, buy the seat first, then the hotel. The reverse order is how people end up on a 05:55 outbound."
        )
    )
    blocks.append(
        p(
            "<strong>Bleisure / remote-friendly jobs.</strong> A Thursday exit after a client workshop, laptop in the cabin bag, Slack on Sunday night from a different timezone. This group will pay for Wi-Fi and a reliable inbound more than they will haggle over €15."
        )
    )
    blocks.append(
        image(
            IMG["square"],
            "Two travellers with coffee in a European old-town square on Saturday morning",
            "The demand side: Saturday morning in a city you reached after work. Hotels, cafes, and museums are the real customers of that Friday night aircraft.",
        )
    )

    blocks.append(h2("Review: what works, what is theatre"))
    blocks.append(
        p(
            "I will be blunt, because “review” sections that only smile are useless."
        )
    )
    blocks.append(
        p(
            "<strong>Low-cost carriers</strong> are excellent at manufacturing a price. They are average at manufacturing a Sunday night that still gets you home. If you can travel with a small backpack, reach a secondary airport without a meltdown, and live with a 2-hour delay, Ryanair/Wizz/easyJet are the correct tool. If you cannot, stop comparing the headline fare to Lufthansa. You are comparing two different objects."
        )
    )
    blocks.append(
        p(
            "<strong>Airline websites</strong> are the cleanest contract: you know who operates the flight. They are also where Friday-after-17:00 filters are usually terrible."
        )
    )
    blocks.append(
        p(
            "<strong>Meta-search + OTA</strong> (Kiwi and similar) is how I actually pay. You see mixed inventory, sometimes a self-connect, sometimes a protected fare. Read whether both legs are on one ticket. A cheap Sunday inbound on a separate ticket is not a weekend product. It is two one-ways with a hole in the middle."
        )
    )
    blocks.append(
        p(
            "<strong>euroweekender.com</strong> is the filter I got tired of not having: round-trip weekends from airports I actually use, evening outbound, same-day Saturday/Sunday trips, and a calendar when I already know the city and only need the cheapest weekend. Booking still happens on Kiwi.com. I do not take your card. I also do not pretend a crawler is a crystal ball — fares move, and the partner page is the contract."
        )
    )
    blocks.append(
        p(
            "What I would not review as “smart”: screenshots of €12 fares with no bags, no airport, and no return time. That content farms clicks. It does not get you home on Sunday."
        )
    )
    blocks.append(
        image(
            IMG["pause"],
            "Traveller with a day bag pausing by a European canal in late afternoon",
            "Same-day trips look romantic until you map the last inbound against the last train. I only book these on routes I already know.",
        )
    )

    blocks.append(h2("Questions people actually ask"))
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
    for q, ans in faqs:
        blocks.append(h3(q))
        blocks.append(p(ans))

    blocks.append(h2("Quality and compliance considerations"))
    blocks.append(p("Cheap is not the same as non-compliant. A few rules I actually use:"))
    blocks.append(
        p(
            "<strong>Know the operating carrier.</strong> Your rights follow the airline that flies the aircraft, and the route, more than the website that took the money. Regulation <strong>(EC) 261/2004</strong> (and the UK version after Brexit, for flights that still fall under it) covers long delays, cancellations, and denied boarding on qualifying services. The Commission publishes the plain-language version under Your Europe → air passenger rights. Search that title on europa.eu before you argue with a gate agent; the blog comment section will not pay for a hotel."
        )
    )
    blocks.append(
        p(
            "<strong>One ticket versus two.</strong> A single booking with a protected connection is a different legal object from two cheap one-ways. I do not do self-transfers on a Sunday inbound unless I can absorb buying a new last-minute seat."
        )
    )
    blocks.append(
        p(
            "<strong>APD, security taxes, and city tourist taxes</strong> are not a “gotcha.” They are on the receipt. Destination city taxes in places like Amsterdam or Paris are paid at the hotel, not at the airline."
        )
    )
    blocks.append(
        p(
            "<strong>GDPR and the booking form.</strong> Put payment details on the known OTA or airline checkout. I would not type a card into a lookalike domain because the fare was €4 lower."
        )
    )
    blocks.append(
        p(
            "<strong>Accessibility and family rules</strong> are where LCCs quietly get expensive: extra seats, assistance lead times, infant paperwork. If that is your trip, price the flag carrier before you fall in love with a secondary-airport departure at 21:50."
        )
    )
    blocks.append(
        p(
            "<strong>Schedule change mail.</strong> Low-cost carriers will move a Friday 18:10 to a Friday 09:40 and still call it the same booking. Read those emails. A 09:40 Friday is a vacation day."
        )
    )
    blocks.append(
        image(
            IMG["gate"],
            "Passengers waiting at a quiet European airport gate at night",
            "Sunday night at the gate. This is where delay care and rerouting stop being a blog topic and start being your Monday morning.",
        )
    )

    blocks.append(h2("My own experience"))
    blocks.append(
        p(
            "I built a weekend-flight searcher because I was tired of doing this by hand from Prague: five tabs, a mental filter for “after 17:00,” and a calendar that still showed me Tuesday. The first versions were ugly. They were also the first time I saw, in one list, that next Friday to Milan was silly money and the Friday after that was not."
        )
    )
    blocks.append(
        p(
            "What I still do, every time, and what no tool fully replaces:"
        )
    )
    blocks.append(
        p(
            "I pick <strong>two departure airports</strong> if I can reach both (for me that is often Prague plus a look at Vienna or Bratislava). I scan <strong>several weekends</strong>, not one. I turn on <strong>evening outbound</strong> when I cannot leave work. I look at the <strong>return landing time</strong> before I look at the cafe I will Instagram. I add <strong>cabin bag and airport bus</strong> before I tell anyone the price."
        )
    )
    blocks.append(
        p(
            "The trips that stuck were not the cheapest cells on the grid. They were the ones where I landed Friday still human, walked a city on Saturday without a suitcase, and did not gamble Sunday on a self-transfer. That sounds dull. It is also why I still fly this way."
        )
    )
    blocks.append(
        p(
            "If you want the same starting point I use, the live board is "
            + a("cheap weekend flights across Europe", EW)
            + ". Compare it with the airline site before you pay. The partner checkout is the contract. Everything above is the map."
        )
    )

    return "\n".join(blocks).strip() + "\n"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    img_dir = OUT_DIR / "images"
    img_dir.mkdir(exist_ok=True)
    for name in IMG.values():
        shutil.copy2(IMAGES / name, img_dir / name)

    html = build_html()
    OUT_HTML.write_text(html, encoding="utf-8")
    # Single file in Downloads root for quick open/copy
    shutil.copy2(OUT_HTML, OUT_NOTE)

    meta = OUT_DIR / "wordpress-fields.txt"
    meta.write_text(
        "\n".join(
            [
                "Paste into WordPress",
                "====================",
                "",
                "1. Post title:",
                "   How Europe’s Weekend Flights Are Actually Built — and Who They’re For",
                "",
                "2. Slug / permalink:",
                "   european-weekend-flights-types-origins-compliance",
                "",
                "3. Excerpt / meta description:",
                "   Short trips of 1–3 nights make up most EU travel. Here is how weekend flights are produced, which types exist, where they fly from, and what passenger rights still apply.",
                "",
                "4. Body:",
                "   In the post editor click the three dots (⋮) → Code editor.",
                "   Open wordpress-post.html, Select All, Copy, paste into the code editor.",
                "   Switch back to Visual. Headings, lists, table, and links become blocks.",
                "",
                "5. Images (the five PNG files in the images folder):",
                "   After paste, five image blocks will look broken. Click each block → Upload",
                "   (or Replace) and pick the matching file:",
                "   - friday-evening-departure.png",
                "   - secondary-airport-apron.png",
                "   - saturday-city-square.png",
                "   - same-day-city-pause.png",
                "   - evening-boarding-gate.png",
                "",
                "   Do not paste images from Word. Upload these PNGs so WordPress stores them.",
                "",
                "6. Contributor bio (author profile, not the post body):",
                "   Jan Sramek runs euroweekender.com, a search tool for cheap European weekend flights and same-day city trips. He is based in the Czech Republic and spends an unreasonable number of Friday evenings testing the same pattern the site is built around: leave after work, come back Sunday, no vacation days. He started the project after too many nights on generic flight searchers that buried after-work departures under mid-week leisure fares. He writes about short-haul travel, secondary airports, and the unglamorous bits — bags, buses, and what EU261 actually does when Sunday goes wrong. When he is not staring at price calendars from Prague, Vienna, or Berlin, he is usually in a city with a cabin bag and a return that still lands before Monday.",
                "",
            ]
        ),
        encoding="utf-8",
    )
    print(OUT_HTML)
    print(OUT_NOTE)
    print(img_dir)


if __name__ == "__main__":
    main()
