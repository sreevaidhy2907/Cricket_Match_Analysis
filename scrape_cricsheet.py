import os
import time
import requests
import zipfile
from selenium import webdriver
from selenium.webdriver.edge.service import Service
from selenium.webdriver.edge.options import Options
from selenium.webdriver.common.by import By

# --------------------------
# SETTINGS
# --------------------------
EDGE_DRIVER_PATH = r"C:\Users\436004\Downloads\edgedriver_win64\msedgedriver.exe"
DOWNLOAD_DIR = os.path.join(os.getcwd(), "data", "json")
TARGET_FILES = [
    "tests_json.zip",  # Test matches
    "odis_json.zip",   # ODI matches
    "t20s_json.zip"    # T20 matches
]
BASE_URL = "https://cricsheet.org/downloads/"

# --------------------------
# SETUP
# --------------------------
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

edge_options = Options()
edge_options.add_argument("--headless=new")  # Remove to see browser
edge_options.add_argument("--disable-gpu")
edge_options.add_argument("--no-sandbox")

service = Service(EDGE_DRIVER_PATH)
driver = webdriver.Edge(service=service, options=edge_options)

# --------------------------
# SCRAPE
# --------------------------
try:
    print(f"[selenium] Opening {BASE_URL} ...")
    driver.get(BASE_URL)
    time.sleep(3)  # Wait for page load

    links = driver.find_elements(By.TAG_NAME, "a")
    found_links = {}

    for link in links:
        href = link.get_attribute("href")
        if href and any(file_name in href for file_name in TARGET_FILES):
            file_name = os.path.basename(href)
            found_links[file_name] = href

    if not found_links:
        print("[ERROR] No target JSON zip links found.")
    else:
        print(f"[INFO] Found {len(found_links)} JSON zip(s): {list(found_links.keys())}")

        for file_name, file_url in found_links.items():
            dest_path = os.path.join(DOWNLOAD_DIR, file_name)
            print(f"[download] {file_url} -> {dest_path}")
            try:
                r = requests.get(file_url, verify=False)  # SSL verify disabled
                with open(dest_path, "wb") as f:
                    f.write(r.content)
                print(f"✅ Saved: {dest_path}")

                # --------------------------
                # UNZIP
                # --------------------------
                print(f"[unzip] Extracting {file_name} ...")
                with zipfile.ZipFile(dest_path, 'r') as zip_ref:
                    zip_ref.extractall(DOWNLOAD_DIR)
                print(f"✅ Extracted {file_name} into {DOWNLOAD_DIR}")

                # Optionally delete the zip after extraction
                os.remove(dest_path)
                print(f"🗑️ Deleted ZIP: {file_name}")

            except Exception as e:
                print(f"❌ Failed to download {file_url} -> {e}")

finally:
    driver.quit()

print(f"[DONE] All JSON files are ready in: {DOWNLOAD_DIR}")