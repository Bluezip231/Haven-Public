"""Exercise the checked-in demo without allowing any external requests."""
import os
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

DEMO = (Path(__file__).resolve().parents[1] / "haven-demo.html").as_uri()


def check(browser, width):
    page = browser.new_page(viewport={"width": width, "height": 800}, reduced_motion="reduce")
    page.set_default_timeout(5000)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: errors.append(r.url) if r.url.startswith(("http:", "https:")) else None)
    page.route("**/*", lambda r: r.continue_() if r.request.url == DEMO else r.abort())
    page.goto(DEMO)
    trace, state = page.locator("#trace"), page.locator("#state")
    send, request = page.locator("#send"), page.locator("#request")

    def click(name):
        page.get_by_role("button", name=name, exact=True).click()

    def switch(name):
        page.locator('[data-scenario="' + name + '"]').click()
        expect(send).to_be_enabled()

    def fits():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width

    send.click()
    expect(trace).to_contain_text("Codex opened example.com")
    expect(state).to_contain_text("Open tab: Example Domain")
    page.locator("#claude-limit").uncheck()
    send.click()
    expect(trace).to_contain_text("Claude returned to the existing")
    click("Close test tab")
    expect(state).to_contain_text("Open test tabs: none")
    fits()

    switch("calendar")
    request.fill("Schedule Library visit")
    send.click()
    expect(send).to_be_disabled()
    expect(state).to_contain_text("No demo events")
    click("Decline")
    expect(trace).to_contain_text("create action was skipped")
    expect(trace).not_to_contain_text("calendar.create")
    expect(state).to_contain_text("No demo events")
    send.click()
    click("Approve event")
    expect(state).to_contain_text("Library visit")
    send.click()
    expect(trace).to_contain_text("calendar.conflict")
    click("Remove demo event")
    expect(state).to_contain_text("No demo events")
    fits()

    switch("crm")
    send.click()
    click("Keep current")
    expect(state).to_contain_text("hello@example.com")
    send.click()
    click("Use partner email")
    expect(state).to_contain_text("studio@example.com")
    send.click()
    expect(trace).to_contain_text("Both sample records now agree")
    fits()

    switch("update")
    send.click()
    click("Connects to Discord")
    expect(state).to_contain_text("version: 2")
    send.click()
    click("Startup times out")
    expect(trace).to_contain_text("supervisor.rollback")
    expect(state).to_contain_text("version: 2")
    click("Reset")
    expect(state).to_contain_text("version: 1")
    switch("crm")
    expect(state).to_contain_text("hello@example.com")
    switch("calendar")
    send.click()
    expect(page.get_by_text("Approve event", exact=True)).to_be_visible()
    switch("browser")
    switch("calendar")
    expect(state).to_contain_text("No demo events")
    expect(page.get_by_text("Approve event", exact=True)).to_have_count(0)
    fits()
    assert not errors, errors
    page.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        for engine in ("chromium", "webkit"):
            channel = os.getenv("CHROME_CHANNEL") if engine == "chromium" else None
            browser = getattr(pw, engine).launch(channel=channel)
            for width in (360, 1280):
                check(browser, width)
                print(engine, width, "all four scenarios passed")
            browser.close()
