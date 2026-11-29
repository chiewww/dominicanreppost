from playwright.sync_api import sync_playwright
from pathlib import Path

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

    OUTPUT.write_text("\n".join(countries) + "\n", encoding="utf-8")

    print(f"Saved {len(countries)} countries to {OUTPUT}")
    for c in countries:
        print(" -", c)


if __name__ == "__main__":
    main()
