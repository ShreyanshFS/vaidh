"""Local Chrome smoke test. No data leaves the machine."""
import os
import subprocess
import sys
import time
import tempfile
from urllib.request import urlopen
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

os.environ["HF_HUB_OFFLINE"]="1"
url="http://127.0.0.1:8591"
server=subprocess.Popen([sys.executable,"-m","streamlit","run","app.py",
                         "--server.headless=true","--server.address=127.0.0.1","--server.port=8591",
                         "--browser.gatherUsageStats=false"])
def snap(name):
    if os.environ.get("VAIDH_PREVIEW"):
        p.screenshot(path=str(Path(tempfile.gettempdir())/("vaidh-"+name+".png")))

def tab(name):
    p.get_by_role("tab",name=name,exact=True).click()
    assert not p.locator('[data-testid="stException"]').count()
    return p.get_by_role("tabpanel").filter(visible=True).first

def select(label,value):
    p.get_by_role("combobox",name=label,exact=True).click()
    p.get_by_role("option",name=value,exact=True).click()

def button(name):
    p.get_by_role("button",name=name,exact=True).click()

def visible(label):
    p.get_by_text(label,exact=False).filter(visible=True).first.wait_for()

def check_switch(tab_name, destination, ready):
    """Check each painted frame, including the interval before Python reruns."""
    tab(tab_name)
    p.evaluate(r"""target => {
        const input = () => document.querySelector('.st-key-client input');
        const old = target === 'Client B' ? 'a' : 'b';
        const previous = '[class*="st-key-private-matter-' + old + '-"]';
        const oldImage = document.querySelector('[data-testid="stImage"] img')?.currentSrc;
        // C07 itself names INR 160,000. Match the private note by its distinctive text.
        const oldText = old === 'a'
            ? /Aster Components|C0[1-9] *\/|Accuracy 7\/9|A-CEDAR|Predicted roles|response_v[12]\.pdf|28 March 2026|30 March 2026|no-dues certificate prevents/i
            : /Malabar Trading|B-LOTUS|private_note\.pdf|Coastal Devices|320,000 remains|No claim checks|No petition is filed/i;
        const report = window.switchReport = {frames:0, leaks:0};
        function frame() {
            if (input()?.value === target) {
                report.frames++;
                const visible = e => e.getClientRects().length > 0;
                const oldSection = [...document.querySelectorAll(previous)].some(visible);
                const oldPage = oldImage && [...document.images].some(e => visible(e) && e.currentSrc === oldImage);
                const oldQuestion = [...document.querySelectorAll('input[aria-label="Question"]')]
                    .some(e => visible(e) && oldText.test(e.value));
                if (oldSection || oldPage || oldQuestion || oldText.test(document.body.innerText))
                    report.leaks++;
            }
            report.id = requestAnimationFrame(frame);
        }
        frame();
    }""",destination)
    select("Client",destination)
    visible(ready)
    p.wait_for_function("""() => document.querySelector('[data-testid="stApp"]')
        .dataset.testScriptState === 'notRunning' && window.switchReport.frames >= 2""")
    report=p.evaluate("() => {cancelAnimationFrame(switchReport.id); return switchReport}")
    print(tab_name,destination,report,flush=True)
    assert report["leaks"]==0,report

def run():
    p.goto(url)
    p.get_by_text("Diagnostics",exact=True).wait_for(timeout=120000)
    doc=tab("Documents")
    visible("Petition")
    snap("documents")
    img=doc.locator('[data-testid="stImage"] img').first
    original=img.get_attribute("src")
    button("INR 80,000 / occurrence 2")
    visible("Character 468")
    expect(img).not_to_have_attribute("src",original)
    snap("marked")
    button("Clear highlight")
    expect(img).to_have_attribute("src",original)
    print("Document highlight and reset passed",flush=True)
    p.get_by_text("Meeting minutes",exact=True).filter(visible=True).first.click()
    visible("Predicted roles")
    snap("minutes")
    p.get_by_text("Details",exact=True).filter(visible=True).first.click()
    visible("Select a detail")
    print("Minutes passed",flush=True)
    tab("Search")
    box=p.get_by_role("textbox",name="Question")
    box.fill("How is compensation for breach of contract assessed?")
    box.press("Enter")
    visible("Short answer")
    button("Use the petition's question")
    visible("Supreme Court of India")
    visible("R.L. Kalathia")
    long_text=p.locator("details.extract:visible summary").first
    long_text.click()
    expect(p.locator("details.extract[open]:visible").first).to_be_visible()
    long_text.click()
    button("[1]")
    visible("Passage [1]")
    snap("search")
    print("Petition and citation passed",flush=True)
    tab("Graph")
    visible("Act extract")
    visible("Mr. Dave submitted")
    button("[2]")
    visible("Passage [2]")
    snap("graph")
    select("Test case","Q09")
    visible("No other permitted source")
    print("Graph and statute-only test passed",flush=True)
    tab("Compare payments")
    visible("missing")
    button("28 March 2026")
    visible("Page 1 / Date")
    select("Reply in use","Corrected reply (v2)")
    visible("30 March 2026")
    visible("response_v1.pdf")
    visible("paid on 28 March 2026")
    snap("payments")
    button("30 March 2026")
    visible("response_v2.pdf")
    visible("paid on 30 March 2026")
    button("Original citation (v1)")
    visible("paid on 28 March 2026")
    visible("Newer reply available")
    button("INR 80,000")
    visible("received only INR 80,000")
    print("v1/v2, old citation and petition sources passed",flush=True)
    tab("Claim checks")
    visible("Accuracy 7/9")
    p.get_by_text("C03 /",exact=False).filter(visible=True).first.click()
    visible("Expected decision")
    snap("claims")
    print("Claims passed",flush=True)
    check_switch("Claim checks","Client B","No claim checks")
    tab("Documents")
    visible("Malabar Trading")
    visible("INR 160,000")
    expect(p.get_by_text("Meeting minutes",exact=True)).to_have_count(0)
    assert "A-CEDAR" not in p.locator("body").text_content()
    tab("Search")
    expect(p.get_by_role("textbox",name="Question")).to_have_value("")
    tab("Compare payments")
    visible("No petition")
    check_switch("Compare payments","Client A","30 March 2026")
    for name,ready_b,ready_a in [
        ("Documents","INR 160,000","Select a detail"),
        ("Search","Malabar Trading","Use the petition's question"),
        ("Graph","Malabar Trading","Aster Components"),
        ("Compare payments","No petition","30 March 2026"),
        ("Claim checks","No claim checks","Accuracy 7/9"),
    ]:
        if name=="Documents":
            tab(name)
            p.get_by_text("Meeting minutes",exact=True).filter(visible=True).first.click()
            visible("Predicted roles")
        if name=="Search":
            tab(name)
            button("Use the petition's question")
            visible("R.L. Kalathia")
        check_switch(name,"Client B",ready_b)
        check_switch(name,"Client A",ready_a)
    p.get_by_text("C07 /",exact=False).filter(visible=True).first.click()
    visible("(hidden)")
    assert "Malabar Trading" not in p.locator("body").inner_text()
    tab("Compare payments")
    select("Reply in use","Original reply (v1)")
    visible("28 March 2026")
    print("Client switch and reply restoration passed",flush=True)
    old=p.context.new_page()
    old.goto(url+"/Minutes")
    old.get_by_text("Predicted roles",exact=False).first.wait_for(timeout=90000)
    old.close()
    print("Legacy Minutes link passed",flush=True)

try:
    with sync_playwright() as w:
        b=w.chromium.launch(channel="chrome")
        context=b.new_context(viewport={"width":1360,"height":920})
        p=context.new_page()
        p.set_default_timeout(60000)
        deadline=time.monotonic()+90
        while True:
            try:
                with urlopen(url+"/_stcore/health", timeout=2) as status:
                    if status.status==200:
                        break
            except OSError:
                pass
            if server.poll() is not None or time.monotonic()>deadline:
                raise RuntimeError("Local Streamlit server did not start")
            time.sleep(.5)
        try:
            run()
        except Exception:
            print(p.locator("body").inner_text()[:1300])
            snap("failure")
            raise
        finally:
            b.close()
finally:
    server.terminate()
