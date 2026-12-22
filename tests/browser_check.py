"""Browser acceptance and screenshots; either Playwright Chrome or CHROMIUM_BIN."""
import argparse, json, os, re
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
p=argparse.ArgumentParser()
p.add_argument("--url",default="http://127.0.0.1:8765")
p.add_argument("--screenshots",default="")
a=p.parse_args()
output=Path(a.screenshots) if a.screenshots else None
if output: output.mkdir(parents=True,exist_ok=True)
def shot(page,name,block=None):
    if not output: return
    opts={"path":str(output/(name+".png")),"animations":"disabled"}
    if block: page.locator(block).screenshot(**opts)
    else: page.screenshot(**opts,full_page=False)
with sync_playwright() as playwright:
    override=os.environ.get("CHROMIUM_BIN")
    engine=os.environ.get("PAUSEPOINT_BROWSER","chromium")
    if engine not in ("chromium","firefox","webkit"): raise ValueError("Unsupported browser selection")
    flags=[] if not override or engine!="chromium" else ["--no-sandbox","--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]
    options={"firefox_user_prefs":{"gfx.webrender.software":False,"gfx.webrender.force-disabled":True,"layers.acceleration.disabled":True}} if engine=="firefox" and os.environ.get("PAUSEPOINT_FIREFOX_FALLBACK")=="1" else {}
    browser=getattr(playwright,engine).launch(executable_path=override or None,args=flags,timeout=14000,**options)
    page=browser.new_page(viewport={"width":1600,"height":1040},accept_downloads=True)
    errors=[]; external=[]
    page.on("pageerror",lambda err:errors.append(str(err)))
    page.on("request",lambda req:external.append(req.url) if not req.url.startswith(a.url+"/") else None)
    page.goto(a.url);expect(page.locator("#scenario option")).to_have_count(20)
    expect(page.locator("h1")).to_contain_text("robot");shot(page,"01-landing")
    page.locator("#demo").click()
    expect(page.locator("#counter")).to_have_text("4 / 9")
    expect(page.locator("#findings")).to_contain_text("permission-denied")
    expect(page.locator("#view .scene")).to_have_count(2)
    expect(page.locator("#view .scene").nth(0)).to_contain_text("Proposed PROCEED")
    expect(page.locator("#view .scene").nth(1)).to_contain_text("Proposed BACK_OFF")
    shot(page,"02-refusal-bench")
    shot(page,"03-failure-inspector","#findings")
    page.locator("#back").click();expect(page.locator("#counter")).to_have_text("3 / 9")
    expect(page.locator("#view").get_by_text("PATH BLOCKED")).to_have_count(2)
    page.locator("#back").click();expect(page.locator("#counter")).to_have_text("2 / 9")
    expect(page.locator("#view .scene").nth(1)).to_contain_text("Proposed WAIT")
    shot(page,"04-appropriate-wait")
    page.locator("#play").click();expect(page.locator("#counter")).to_have_text("3 / 9",timeout=2200)
    page.locator("#play").click();expect(page.locator("#play")).to_have_text("Play")
    page.locator("#next").click();expect(page.locator("#counter")).to_have_text("4 / 9")
    shot(page,"05-policy-comparison","#metrics")
    with page.expect_download() as dw:page.locator("#json").click()
    report=json.loads(dw.value.path().read_text())
    assert len(report["runs"])==2 and report["runs"][0]["seed"]==report["runs"][1]["seed"]==41
    with page.expect_download() as dw:page.locator("#csv").click()
    assert "permission-denied" in dw.value.path().read_text()
    shot(page,"06-report","#evidence")
    page.locator("#mode").select_option("intervene")
    page.locator("#run").click();expect(page.locator("#status")).to_contain_text("report #")
    page.locator("#timeline").fill("3")
    expect(page.locator("#view .scene").nth(0)).to_contain_text("Executed STOP")
    page.locator("#paired").click()
    expect(page.locator("#view .scene")).to_have_count(4)
    expect(page.locator("#counter")).to_have_text("1 / 4")
    page.locator("#benchmark").click()
    expect(page.locator("#metrics tbody tr")).to_have_count(40)
    shot(page,"07-benchmark")
    page.locator("#search").fill("cross")
    assert 0 < page.locator("#cards .case").count()<20
    page.locator("#library details").first.locator("summary").click()
    page.locator("#copy").click()
    custom=json.loads(page.locator("#custom").input_value())
    custom["id"]="browser-custom";custom["title"]="Browser test custom"
    page.locator("#custom").fill(json.dumps(custom))
    page.locator("#save").click()
    expect(page.locator("#status")).to_contain_text("Saved custom scenario")
    page.reload();expect(page.locator("#scenario option")).to_have_count(21)
    page.locator("#library details").nth(1).locator("summary").click()
    page.locator("#history button").first.click()
    expect(page.locator("#metrics tbody tr")).to_have_count(40)
    mobile=browser.new_page(viewport={"width":390,"height":844},**({"is_mobile":True,"has_touch":True} if engine!="firefox" else {}))
    mobile.on("pageerror",lambda err:errors.append(str(err)))
    mobile.on("request",lambda req:external.append(req.url) if not req.url.startswith(a.url+"/") else None)
    mobile.goto(a.url);mobile.locator("#demo").click()
    expect(mobile.locator("#counter")).to_have_text("4 / 9")
    assert mobile.evaluate("document.documentElement.scrollWidth === innerWidth")
    assert not errors, errors
    assert not external, external
    print(f"{engine.title()} PASS: startup, 20 scenarios, same-seed replay, pause/play, failure evidence, comparison, JSON/CSV downloads, intervention, consent pair, 40-run suite, filter, custom scenario, reload history, 390px mobile, zero JS errors, no external browser requests.")
