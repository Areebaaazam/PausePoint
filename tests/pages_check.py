"""Check the static demo via a real Chromium browser, including downloads and mobile."""
import argparse, json
from playwright.sync_api import sync_playwright
p=argparse.ArgumentParser()
p.add_argument("--url",required=True)
p.add_argument("--chromium")
a=p.parse_args()
with sync_playwright() as w:
    b=w.chromium.launch(executable_path=a.chromium,args=["--no-sandbox","--enable-unsafe-swiftshader","--use-angle=swiftshader"])
    for width in (1440,390):
        page=b.new_page(viewport={"width":width,"height":900},accept_downloads=True)
        errors=[]
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.goto(a.url)
        page.wait_for_function("document.querySelectorAll('#scenario option').length===20")
        page.locator("#demo").click()
        page.wait_for_function("document.querySelector('#counter').textContent==='4 / 9'")
        assert page.locator("#view .scene").count()==2
        assert "permission-denied" in page.locator("#findings").inner_text()
        with page.expect_download() as d:
            page.locator("#json").click()
        result=json.load(open(d.value.path()))
        assert result["recorded_replay"] and len(result["runs"])==2
        assert [r["metrics"]["behavior_score"] for r in result["runs"]]==[78,100]
        page.locator("#next").click()
        assert page.locator("#counter").inner_text()=="5 / 9"
        page.locator("#paired").click()
        page.wait_for_function("document.querySelector('#view').dataset.layout==='pair'")
        assert page.locator("#view .scene").count()==4
        page.locator("#seed").select_option("2026")
        page.locator("#benchmark").click()
        page.wait_for_function("document.querySelectorAll('#metrics tbody tr').length===40")
        page.locator("#mode").select_option("intervene")
        page.locator("#scenario").select_option("not-now")
        page.locator("#run").click()
        page.wait_for_function("document.querySelector('#metrics caption').textContent.includes('intervene')")
        assert "INTERVENTION" in page.locator("#view").inner_text()
        assert not errors,errors
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2")
        print(f"PASS {width}px: 20 scenarios, replay, JSON, consent pair, benchmark, intervention, no JS errors; renderer "+str(page.locator("#view [data-renderer]").first.get_attribute("data-renderer")))
        page.close()
    b.close()
