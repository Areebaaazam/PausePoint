"""Black-box local browser acceptance for authoritative lane geometry and render budget."""
import argparse
import os
from playwright.sync_api import sync_playwright, expect

p=argparse.ArgumentParser()
p.add_argument("--url",default="http://127.0.0.1:8765")
a=p.parse_args()
exe=os.environ.get("CHROMIUM_BIN")
args=["--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]
if exe: args+=["--no-sandbox","--disable-dev-shm-usage"]

with sync_playwright() as p:
    b=p.chromium.launch(executable_path=exe or None,args=args)
    page=b.new_page(viewport={"width":1440,"height":960},reduced_motion="reduce")
    assert page.goto(a.url).ok
    expect(page.locator("#preview-stage canvas")).to_have_attribute("data-snapshot","preview")
    with page.expect_response(lambda r:r.url.endswith("/api/runs") and r.request.method=="POST") as w:
        page.locator("#demo").click()
    report=w.value.json()
    expect(page.locator("#counter")).to_have_text("4 / 9")
    page.locator("#back").click()
    expect(page.locator("#counter")).to_have_text("3 / 9")
    first,second=[run["timeline"][2] for run in report["runs"]]
    assert first["world"]["obstruction_x"]==second["world"]["obstruction_x"]
    assert first["world"]["obstruction_x"] is not None
    for i,step in enumerate((first,second)):
        w=step["world"]
        view=page.locator("#view canvas").nth(i)
        expect(view).to_have_attribute("data-snapshot","recorded")
        expect(view).to_have_attribute("data-robot-coordinate",str(w["robot_after"]))
        expect(view).to_have_attribute("data-recipient-coordinate",str(w["recipient_x"]))
        expect(view).to_have_attribute("data-space-radius",str(w["personal_space"]))
        expect(view).to_have_attribute("data-obstruction-coordinate",str(w["obstruction_x"]))
        expect(view).to_have_attribute("data-playback","recorded")
    assert page.evaluate("""e=>{
        const make=x=>pausePoint3D.make(x,false).toDataURL();
        const baseline=make(e);const copy=structuredClone(e);
        copy.robot_x=0;copy.robot_before=0;copy.frame.recipient_x=3;copy.frame.personal_space=1;copy.frame.obstruction=false;
        const invariant=make(copy)===baseline;
        copy.world.robot_after=0;
        const transforms=make(copy)!==baseline;
        copy.world.robot_after=e.world.robot_after;
        copy.world.obstruction_x=e.world.obstruction_x-8;
        const movesHazard=make(copy)!==baseline;
        copy.world.obstruction_x=e.world.lane_max+1;
        const rejectsInvalid=pausePoint3D.make(copy,false)===null;
        const legacy=structuredClone(e);delete legacy.world;
        const old=pausePoint3D.make(legacy,false);
        return invariant&&transforms&&movesHazard&&rejectsInvalid&&old.dataset.snapshot==="legacy"&&!old.dataset.obstructionCoordinate
    }""",first),"Canonical world did not fully govern rendered pixels"
    # Bounds: one real bounded interpolation against distinct recorded endpoints, then only a settled recorded frame.
    motion=b.new_page(viewport={"width":1440,"height":960},reduced_motion="no-preference")
    assert motion.goto(a.url).ok
    budget=motion.evaluate("""async e=>{
      const original=CanvasRenderingContext2D.prototype.drawImage;
      let draws=0;
      CanvasRenderingContext2D.prototype.drawImage=function(...args){draws++;return original.apply(this,args)};
      try{
       const c=pausePoint3D.make(e,true);if(!c)return null;
       const initial=c.dataset.playback;
       document.querySelector("#preview-stage").append(c);
       await new Promise(r=>setTimeout(r,770));
       const final=c.dataset.playback;const observed=draws;
       c.remove();
       return {initial,final,draws:observed,width:c.width,height:c.height};
      }finally{CanvasRenderingContext2D.prototype.drawImage=original}
    }""",report["runs"][0]["timeline"][0])
    assert budget["initial"]=="interpolating-view",budget
    assert budget["final"]=="recorded" and 2<=budget["draws"]<=11,budget
    assert (budget["width"],budget["height"])==(1080,620), budget
    b.close()
    no_gpu=p.chromium.launch(executable_path=exe or None,args=(["--no-sandbox"] if exe else [])+["--disable-webgl"])
    page=no_gpu.new_page()
    page.goto(a.url)
    page.locator("#demo").click()
    expect(page.locator("#counter")).to_have_text("4 / 9")
    page.locator("#back").click()
    expect(page.locator("#view svg").first).to_have_attribute("data-obstruction-coordinate",str(first["world"]["obstruction_x"]))
    expect(page.locator("#view svg").first).to_have_attribute("data-robot-coordinate",str(first["world"]["robot_after"]))
    no_gpu.close()
print("PASS: recorded WebGL and SVG share actual world coordinates, both policies see the same obstruction, contradictory legacy fields cannot move pixels, moving authoritative coordinates changes pixels, invalid geometry is rejected, legacy hazard geometry is not invented.")
print(f"PASS: 1,080×620 per scene, {budget['draws']} draws within the 11-paint per-step ceiling, settled recorded frame. This is a render bound, not a hardware FPS claim.")
