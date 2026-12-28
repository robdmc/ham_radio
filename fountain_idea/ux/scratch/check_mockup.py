# /// script
# dependencies = ["playwright"]
# ///
"""Checks mockup.html by clicking through it in headless Chrome (needs Chrome installed).

uv run check_mockup.py         every check, in parallel
uv run check_mockup.py mail    one check
"""
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

U = Path(__file__).resolve().with_name("mockup.html").as_uri()
CHECKS = "layout panels send override stop hold noanswer cq mail tune".split()
if len(sys.argv) == 1:
    runs = [subprocess.Popen([sys.executable, __file__, c]) for c in CHECKS]
    sys.exit(any([r.wait() for r in runs]))
which = sys.argv[1]
assert which in CHECKS, f"checks are {CHECKS}"
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome"); errs = []
    pg = b.new_page(viewport={"width": 1440, "height": 900}); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(U); pg.wait_for_timeout(500)
    assert pg.get_attribute("#txhold", "aria-pressed") == "true" and pg.is_visible("#wait"), "must start held"
    pg.click("#txon")
    names = lambda: pg.locator(".pane header b").all_inner_texts()
    act = lambda: pg.locator(".pane.focus header b").all_inner_texts()
    side = lambda n: pg.locator(f"#side .item:has-text('{n}')").first.click()
    count = lambda n: pg.locator("#where button").nth(n - 1).click()
    say = lambda t: (pg.locator(".pane.focus textarea").fill(t), pg.keyboard.press("Enter"))
    if which == "panels":
        pg.locator(".pane").nth(1).click(position={"x": 200, "y": 200}); count(1); assert names() == ["Weather net"], names()
        count(3); assert act() == ["Empty"]; side("W9XKD"); count(2); assert "W9XKD" in names() and act() == ["W9XKD"] and "Empty" not in names(), names()
        side("Weather net"); assert act() == ["Weather net"] and len(set(names())) == 2, names()
        pg.keyboard.press("Alt+Digit2"); assert act() == names()[1:]
    if which == "send":
        pg.wait_for_selector("text=Hearing 1 signal"); say("Snow until noon tomorrow"); pg.wait_for_selector("text=Waiting until the signal coming in"); pg.wait_for_selector("text=Sending to N4XAR", timeout=15000)
        pg.wait_for_selector(".msg.delivered:has-text('noon tomorrow')", timeout=30000)
    if which == "override":
        side("W9XKD"); pg.wait_for_selector("text=Hearing 1 signal"); say("Are you there?"); pg.locator("text=Send now").click(); pg.wait_for_selector("text=Sending to W9XKD", timeout=3000)
    if which == "stop":
        side("W9XKD"); say("x" * 400); pg.wait_for_selector("text=Sending to W9XKD", timeout=20000); pg.wait_for_timeout(300); pg.keyboard.press("Escape"); pg.wait_for_selector("#bar.held", timeout=1000); pg.wait_for_timeout(200)
        assert pg.locator("#wait button:has-text('W9XKD')").count() == 1 and "Held" in pg.locator(".msg.waiting .st").inner_text()
        pg.click("#txon"); pg.wait_for_selector("text=Sending to W9XKD", timeout=20000)
    if which == "noanswer":
        side("KA1XSV"); say("Hello"); pg.wait_for_selector("text=No answer from KA1XSV", timeout=45000); pg.locator("text=Leave as mail").click(); pg.wait_for_selector("text=Left with the network")
    if which == "cq":
        pg.locator("text=Call CQ").click(); pg.wait_for_selector("#side .unread:has-text('WB8XHN')", timeout=30000); assert "WB8XHN" not in names(), names()
    if which == "mail":
        row = lambda n: " ".join(pg.locator(f"#side .item:has-text('{n}')").first.inner_text().split())
        assert row("Dana") == "Dana 1", row("Dana"); before = names()
        pg.click("text=Check now"); pg.wait_for_selector("#side .hold", timeout=20000); assert "2 waiting" in row("Mom") and "1 waiting" in row("Sam"), (row("Mom"), row("Sam")); pg.wait_for_timeout(2300)
        pg.wait_for_selector("#mailnote:has-text('Checked')", timeout=20000); assert row("Mom") == "Mom 2" and row("Sam") == "Sam 1" and names() == before, (row("Mom"), names())
        side("Mom"); assert act() == ["Mom"] and row("Mom").endswith("text"); say("Warm and dry. Two inches so far.")
        pg.wait_for_selector("text=The network has it", timeout=20000); side("Sam"); pg.click("text=Check now"); pg.wait_for_selector("#side .item.unread:has-text('Mom')", timeout=30000)
        side("Mom"); assert pg.locator("text=Sent on as a text message").count() == 2
        pg.wait_for_selector("text=Checking", state="detached", timeout=20000); pg.click("text=Check now"); pg.wait_for_selector("text=Nothing new", timeout=20000)
    if which == "tune":
        bx = pg.locator("#tx").bounding_box(); pg.mouse.move(bx["x"] + 20, bx["y"] + 80); pg.mouse.down(); pg.mouse.move(bx["x"] + 220, bx["y"] + 80, steps=5); pg.mouse.up(); assert pg.is_visible("#pin"); pg.click("#pin"); assert not pg.is_visible("#pin")
        a = pg.inner_text("#scale"); pg.locator("#over").click(position={"x": 300, "y": 12}); pg.wait_for_timeout(300); assert pg.inner_text("#scale") != a
    if which == "hold":
        pg.wait_for_selector("text=Hearing 1 signal"); pg.click("#txhold"); assert pg.inner_text(".pane.focus .send") == "Queue"
        say("First one"); say("Second one"); pg.locator("text=Call CQ").click(); pg.locator("text=Call CQ").click(); pg.locator("text=Check now").first.click()
        pg.wait_for_selector("text=4 waiting"); sent = 0
        pg.wait_for_function("incoming.length === 0", timeout=20000)
        for _ in range(20): pg.wait_for_timeout(100); sent += pg.evaluate("radio.mode === 'send'")
        assert sent == 0; side("N4XAR"); pg.wait_for_selector("text=has not been told it arrived")
        pg.locator("#wait button:has-text('N4XAR')").nth(1).click(); assert pg.locator(".pane.focus textarea").input_value() == "Second one"
        pg.locator("#wait button:has-text('CQ')").click(); pg.locator("#wait button:has-text('Mail check')").click(); assert "1 waiting" in pg.inner_text("#wait")
        pg.click("text=then hold again"); pg.wait_for_selector("text=Sending to N4XAR", timeout=15000); say("Later one"); pg.wait_for_selector("#bar.held", timeout=20000)
        assert pg.locator(".msg.delivered:has-text('First one')").count() == 1 and "1 waiting" in pg.inner_text("#wait"), pg.inner_text("#wait")
        pg.click("#txon"); pg.wait_for_selector(".msg.delivered:has-text('Later one')", timeout=30000)
    if which == "layout":
        for held in (0, 1):
          if held: pg.click("#txhold"); say("Hello")
          for w, h in [(1440, 900), (1280, 620), (900, 700), (400, 800)]:
            pg.set_viewport_size({"width": w, "height": h}); pg.wait_for_timeout(200)
            bot = pg.eval_on_selector_all(".pane", "e => e.filter(x => x.offsetParent).map(x => x.getBoundingClientRect().bottom)"); assert bot and all(abs(x - (h - 10)) <= 1 for x in bot), (held, w, h, bot)
    assert not errs, errs
    print("ok", which); b.close()
