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
ICONS = os.path.join(ROOT, "assets", "icons")
RAW_ICON_BASE = "https://raw.githubusercontent.com/hintryer/IOSlist/main/assets/icons"
os.makedirs(ICONS, exist_ok=True)

apps = []


def extract_icon(archive, info):
    names = archive.namelist()
    preferred = []

    icons = info.get("CFBundleIcons", {}) if info else {}
    primary = icons.get("CFBundlePrimaryIcon", {}) if isinstance(icons, dict) else {}
    if isinstance(primary, dict):
        preferred.extend(primary.get("CFBundleIconFiles", []) or [])
    if info:
        preferred.extend(info.get("CFBundleIconFiles", []) or [])

    for base in preferred:
        for name in names:
            lower_name = name.lower()
            if lower_name.endswith((".png", ".jpg", ".jpeg")):
                if base.lower() in os.path.basename(lower_name):
                    return name

    candidates = []
    for name in names:
        lower_name = name.lower()
        if lower_name.endswith(".png") and ".app/" in lower_name:
            basename = os.path.basename(lower_name)
            if "icon" in basename or "app" in basename:
                candidates.append(name)

    best = None
    best_size = 0
    for name in candidates:
        try:
            size = len(archive.read(name))
            if size > best_size:
                best = name
                best_size = size
        except Exception:
            continue
    return best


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
    info = {}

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

    icon_url = f"https://github.com/{developer}.png?size=512" if developer != "Unknown" else None
    try:
        with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
            icon_name = extract_icon(archive, info)
            if icon_name:
                icon_path = os.path.join(ICONS, f"{bundle_id}.png")
                with archive.open(icon_name) as source, open(icon_path, "wb") as target:
                    target.write(source.read())
                icon_url = f"{RAW_ICON_BASE}/{bundle_id}.png"
    except Exception:
        pass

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
        "iconURL": icon_url,
        "versions": [{
            "version": str(app_version),
            "date": release_date,
            "downloadURL": url,
            "localizedDescription": description,
            "size": len(response.content),
            "minOSVersion": "17.0"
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
