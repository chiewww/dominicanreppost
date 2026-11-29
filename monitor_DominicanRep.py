from playwright.sync_api import sync_playwright
from pathlib import Path
import unicodedata

URL = "https://inposdom.gob.do/#lospaises"
OUTPUT = Path("DominicanRep_output.txt")

# Every country card has a flag image with alt text "Bandera de <Country>"
FLAG_SELECTOR = 'img[alt^="Bandera de"]'

# For each flag, find the smallest container holding only that one flag,
# and read its heading (the country name). Fall back to the alt text.
EXTRACT_JS = r"""
() => {
  const flagSel = 'img[alt^="Bandera de"]';
  const names = [];
  document.querySelectorAll(flagSel).forEach(img => {
    let name = '';
    let el = img.parentElement;
    while (el && el.querySelectorAll(flagSel).length === 1) {
      const h = el.querySelector('h1,h2,h3,h4,h5,h6');
      if (h && h.textContent.trim()) {
        name = h.textContent.trim();
        break;
      }
      el = el.parentElement;
    }
    if (!name) {
      name = (img.getAttribute('alt') || '').replace(/^Bandera de\s*/i, '').trim();
    }
    if (name) names.push(name.replace(/\s+/g, ' '));
  });
  return names;
}
"""

# Spanish -> English country names
SPANISH_TO_ENGLISH = {
    # North and Central America
    "Estados Unidos": "United States",
    "Canadá": "Canada",
    "México": "Mexico",
    "Guatemala": "Guatemala",
    "Belice": "Belize",
    "Honduras": "Honduras",
    "El Salvador": "El Salvador",
    "Nicaragua": "Nicaragua",
    "Costa Rica": "Costa Rica",
    "Panamá": "Panama",
    "Groenlandia": "Greenland",
    # Caribbean
    "Antigua y Barbuda": "Antigua and Barbuda",
    "Bahamas": "Bahamas",
    "Barbados": "Barbados",
    "Bermudas": "Bermuda",
    "Cuba": "Cuba",
    "Curazao": "Curaçao",
    "Aruba": "Aruba",
    "Bonaire": "Bonaire",
    "Dominica": "Dominica",
    "Granada": "Grenada",
    "Guadalupe": "Guadeloupe",
    "Haití": "Haiti",
    "Isla Caimán": "Cayman Islands",
    "Islas Caimán": "Cayman Islands",
    "Islas Turcas y Caicos": "Turks and Caicos Islands",
    "Islas Vírgenes Británicas": "British Virgin Islands",
    "Islas Vírgenes de los Estados Unidos": "U.S. Virgin Islands",
    "Islas Vírgenes Americanas": "U.S. Virgin Islands",
    "Jamaica": "Jamaica",
    "Martinica": "Martinique",
    "Montserrat": "Montserrat",
    "Anguila": "Anguilla",
    "Puerto Rico": "Puerto Rico",
    "República Dominicana": "Dominican Republic",
    "San Cristóbal y Nieves": "Saint Kitts and Nevis",
    "San Martín": "Saint Martin",
    "Sint Maarten": "Sint Maarten",
    "San Vicente y las Granadinas": "Saint Vincent and the Grenadines",
    "Santa Lucía": "Saint Lucia",
    "Trinidad y Tobago": "Trinidad and Tobago",
    # South America
    "Argentina": "Argentina",
    "Bolivia": "Bolivia",
    "Brasil": "Brazil",
    "Chile": "Chile",
    "Colombia": "Colombia",
    "Ecuador": "Ecuador",
    "Guyana": "Guyana",
    "Guayana Francesa": "French Guiana",
    "Paraguay": "Paraguay",
    "Perú": "Peru",
    "Surinam": "Suriname",
    "Uruguay": "Uruguay",
    "Venezuela": "Venezuela",
    # Europe
    "Alemania": "Germany",
    "Andorra": "Andorra",
    "Austria": "Austria",
    "Bélgica": "Belgium",
    "Bulgaria": "Bulgaria",
    "Croacia": "Croatia",
    "Dinamarca": "Denmark",
    "Escocia": "Scotland",
    "Eslovaquia": "Slovakia",
    "Eslovenia": "Slovenia",
    "España": "Spain",
    "Estonia": "Estonia",
    "Finlandia": "Finland",
    "Francia": "France",
    "Gales": "Wales",
    "Grecia": "Greece",
    "Holanda": "Netherlands",
    "Hungría": "Hungary",
    "Inglaterra": "England",
    "Irlanda": "Ireland",
    "Irlanda del Norte": "Northern Ireland",
    "Islandia": "Iceland",
    "Italia": "Italy",
    "Letonia": "Latvia",
    "Lituania": "Lithuania",
    "Luxemburgo": "Luxembourg",
    "Malta": "Malta",
    "Mónaco": "Monaco",
    "Noruega": "Norway",
    "Países Bajos": "Netherlands",
    "Polonia": "Poland",
    "Portugal": "Portugal",
    "Reino Unido": "United Kingdom",
    "República Checa": "Czech Republic",
    "Chequia": "Czech Republic",
    "Rumania": "Romania",
    "Rumanía": "Romania",
    "Rusia": "Russia",
    "Serbia": "Serbia",
    "Suecia": "Sweden",
    "Suiza": "Switzerland",
    "Turquía": "Turkey",
    "Ucrania": "Ukraine",
    "Chipre": "Cyprus",
    # Asia and Middle East
    "Arabia Saudita": "Saudi Arabia",
    "Arabia Saudí": "Saudi Arabia",
    "Bangladés": "Bangladesh",
    "China": "China",
    "Corea del Sur": "South Korea",
    "Emiratos Árabes Unidos": "United Arab Emirates",
    "Filipinas": "Philippines",
    "Hong Kong": "Hong Kong",
    "India": "India",
    "Indonesia": "Indonesia",
    "Israel": "Israel",
    "Japón": "Japan",
    "Jordania": "Jordan",
    "Kuwait": "Kuwait",
    "Líbano": "Lebanon",
    "Malasia": "Malaysia",
    "Pakistán": "Pakistan",
    "Catar": "Qatar",
    "Qatar": "Qatar",
    "Singapur": "Singapore",
    "Sri Lanka": "Sri Lanka",
    "Tailandia": "Thailand",
    "Taiwán": "Taiwan",
    "Vietnam": "Vietnam",
    # Africa
    "Argelia": "Algeria",
    "Egipto": "Egypt",
    "Etiopía": "Ethiopia",
    "Ghana": "Ghana",
    "Kenia": "Kenya",
    "Marruecos": "Morocco",
    "Nigeria": "Nigeria",
    "Senegal": "Senegal",
    "Sudáfrica": "South Africa",
    "Túnez": "Tunisia",
    # Oceania
    "Australia": "Australia",
    "Nueva Zelanda": "New Zealand",
    "Fiyi": "Fiji",
}


def normalize(name):
    """Lowercase, strip accents and extra spaces, so lookups are forgiving."""
    text = unicodedata.normalize("NFKD", name)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return " ".join(text.lower().split())


LOOKUP = {normalize(es): en for es, en in SPANISH_TO_ENGLISH.items()}


def to_english(spanish_name):
    return LOOKUP.get(normalize(spanish_name))


def click_todos(page):
    """Make sure the 'Todos' tab is selected (it usually is by default)."""
    try:
        tabs = page.get_by_text("Todos", exact=True)
        for n in range(tabs.count()):
            tab = tabs.nth(n)
            if tab.is_visible():
                tab.click()
                page.wait_for_timeout(2000)
                return
    except Exception:
        pass


def click_show_more(page):
    """Click 'Mostrar más' repeatedly if the site uses it."""
    for _ in range(30):
        buttons = page.locator("text=Mostrar")
        found = False
        for n in range(buttons.count()):
            try:
                btn = buttons.nth(n)
                if btn.is_visible():
                    btn.click()
                    page.wait_for_timeout(2000)
                    found = True
                    break
            except Exception:
                continue
        if not found:
            break


def get_countries():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        context = browser.new_context(
            viewport={"width": 1366, "height": 900},
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
        )
        page = context.new_page()

        page.goto(URL, wait_until="load", timeout=90000)

        # Wait until the flag images exist in the page (visible or not)
        page.wait_for_selector(FLAG_SELECTOR, state="attached", timeout=60000)

        # Scroll to the countries section so any lazy content loads
        try:
            page.locator(FLAG_SELECTOR).first.scroll_into_view_if_needed(timeout=10000)
        except Exception:
            pass
        page.wait_for_timeout(3000)

        click_todos(page)
        click_show_more(page)

        countries = page.evaluate(EXTRACT_JS)

        print("Countries found:", len(countries))

        browser.close()

    return countries


def main():
    countries = get_countries()

    if not countries:
        raise Exception("No countries found")

    countries = sorted(set(countries))

    lines = [f"Total countries: {len(countries)}", ""]
    missing = []

    for name in countries:
        english = to_english(name)
        if english is None:
            missing.append(name)
            lines.append(f"{name} (?)")
        else:
            lines.append(f"{name} ({english})")

    OUTPUT.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"Saved {len(countries)} countries to {OUTPUT}")
    print("\n".join(lines))

    if missing:
        print("\nWARNING: No English name for these countries.")
        print("Add them to SPANISH_TO_ENGLISH in the script:")
        for name in missing:
            print(" -", name)


if __name__ == "__main__":
    main()
