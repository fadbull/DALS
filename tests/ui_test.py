"""Run the dashboard UI tests against a snapshot."""
import sys
import traceback

from playwright.sync_api import sync_playwright

from ui_test_support import TESTS, UI, build_page
import ui_cases_indicators
import ui_cases_layout
import ui_cases_draw_create
import ui_cases_draw_edit
import ui_cases_draw_extra
import ui_cases_positions


def main():
    snap = sys.argv[1] if len(sys.argv) > 1 else "/tmp/snap.json"
    page_path = build_page(snap)
    fails, errors = 0, []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1500, "height": 860})
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        pg.goto("file://" + page_path)
        pg.wait_for_function("window.DRAWN && Object.keys(window.DRAWN).length > 0")
        ui = UI(pg)
        for fn in TESTS:
            try:
                fn(ui)
                print("ok  ", fn.__name__)
            except Exception as e:                       # noqa: BLE001
                fails += 1
                print("FAIL", fn.__name__, "—", e if isinstance(e, AssertionError) else traceback.format_exc(limit=2))
        b.close()
    if errors:
        fails += 1
        print("FAIL ошибки JS в консоли:", errors[:5])
    print(f"\nUI: {len(TESTS) - fails}/{len(TESTS)} пройдено")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
