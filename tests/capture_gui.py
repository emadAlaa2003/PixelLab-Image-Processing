"""Optional GUI smoke test and report screenshot capture.
Requires playwright and its Chromium browser (python -m playwright install chromium).
Run with server active, from project root.
"""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"results"
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get("PIXELLAB_CHROMIUM"),headless=True,args=["--no-sandbox"])
    page=browser.new_page(viewport={"width":1440,"height":1000},device_scale_factor=1,accept_downloads=True)
    errors=[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto("http://127.0.0.1:8765")
    page.wait_for_function("document.getElementById('status').textContent.includes('Image loaded')")
    def module(name):
        page.locator("#modules button").filter(has_text=name).click()
    def sample(file):
        page.locator(f"[data-sample='{file}']").click()
        page.wait_for_function("(name) => document.getElementById('filemeta').textContent.startsWith(name + ' ·') && document.getElementById('status').textContent.includes('Image loaded')",arg=file)
    def apply(key):
        page.select_option("#algorithm",key)
        page.click("#apply")
        page.wait_for_function("document.getElementById('status').textContent.includes('Completed in')")
    module("Enhancement")
    sample("low_contrast.png");apply("stretch")
    page.screenshot(path=str(OUT/"gui_enhancement.png"),full_page=True)
    assert "Contrast stretching" in page.locator("#result-label").inner_text()
    module("Filtering & noise");sample("peppers.jpg");apply("impulse")
    page.select_option("#source","current");apply("median")
    assert "previous result" in page.locator("#history").inner_text()
    page.screenshot(path=str(OUT/"gui_restoration.png"),full_page=True)
    module("Feature analysis");sample("objects.png");page.select_option("#algorithm","components")
    page.select_option("#param-foreground","Dark");page.click("#apply")
    page.wait_for_function("document.getElementById('status').textContent.includes('Completed in')")
    assert page.locator("#object-rows tr").count()==6
    page.get_by_role("button",name="Object boxes").click()
    page.screenshot(path=str(OUT/"gui_objects.png"),full_page=True)
    with page.expect_download() as csv:
        page.click("#csv")
    assert csv.value.suggested_filename=="object_measurements.csv"
    module("Compression");sample("peppers.jpg");apply("jpeg")
    with page.expect_download() as jpg:page.click("#save")
    assert jpg.value.suggested_filename.endswith(".jpg")
    page.screenshot(path=str(OUT/"gui_compression.png"),full_page=True)
    page.click("#reset");assert page.locator("#result-label").inner_text()=="Original state"
    page.set_input_files("#file",str(ROOT/"samples/objects.png"))
    page.wait_for_function("document.getElementById('status').textContent.includes('Image loaded')")
    page.set_viewport_size({"width":390,"height":844})
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    page.screenshot(path=str(OUT/"gui_mobile.png"),full_page=True)
    assert not errors,errors
    print("GUI smoke test passed: load, select, chain, count, export CSV, save JPEG, reset, upload, narrow layout.")
    browser.close()
