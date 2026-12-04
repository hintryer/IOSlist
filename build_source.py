import glob
import io
import json
import os
import plistlib
import zipfile
import datetime

import requests

ROOT = os.path.dirname(os.path.abspath(__file__))
BUCKET = os.path.join(ROOT, "bucket")
OUT = os.path.join(ROOT, "list.json")

apps = []

for path in glob.glob(os.path.join(BUCKET, "*.json")):
    with open(path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    url = manifest.get("url", "")
    if not url.lower().endswith(".ipa"):
        continue

    response = requests.get(url, timeout=60, verify=False)
    response.raise_for_status()

    bundle_id = None
    app_version = manifest.get("version")
    app_name = os.path.splitext(os.path.basename(path))[0]

    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        plist_names = [name for name in archive.namelist() if name.endswith(".app/Info.plist")]
        if plist_names:
            try:
                info = plistlib.loads(archive.read(plist_names[0]))
                bundle_id = info.get("CFBundleIdentifier")
                app_version = info.get("CFBundleShortVersionString") or app_version
                app_name = info.get("CFBundleDisplayName") or info.get("CFBundleName") or app_name
            except Exception:
                pass

    if not bundle_id:
        bundle_id = "com.ioslist." + os.path.splitext(os.path.basename(path))[0].replace("-", "")

    description = manifest.get("description") or app_name
    homepage = manifest.get("homepage") or ""
    developer = homepage.rstrip("/").split("/")[-2] if homepage.startswith("https://github.com/") else "Unknown"

    release_date = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

    app = {
        "name": app_name,
        "bundleIdentifier": bundle_id,
        "developerName": developer,
        "subtitle": description,
        "localizedDescription": description,
        "downloadURL": url,
        "size": len(response.content),
        "version": str(app_version),
        "versionDate": release_date,
        "versions": [{
            "version": str(app_version),
            "date": release_date,
            "downloadURL": url,
            "localizedDescription": description,
            "size": len(response.content),
            "minOSVersion": "15.0"
        }]
    }
    apps.append(app)

apps.sort(key=lambda item: item["name"].lower())
source = {
    "name": "IOSlist SideInstall Source",
    "identifier": "com.ioslist.sideinstall",
    "sourceURL": "https://raw.githubusercontent.com/hintryer/IOSlist/main/list.json",
    "subtitle": "iOS applications packaged from the IOSlist bucket",
    "description": "Unsigned iOS IPA downloads maintained through this repository. Install and sign them with SideStore or another sideloading tool.",
    "tintColor": "007AFF",
    "featuredApps": [app["bundleIdentifier"] for app in apps[:5]],
    "apps": apps,
    "news": []
}

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(source, f, ensure_ascii=False, indent=2)

print("Generated", len(apps), "IPA apps in", OUT)
