import argparse
import os
import re
import sys
from pathlib import Path
from typing import Iterable, Optional, Union

import requests
from packaging.version import InvalidVersion, Version

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
GITHUB_REPOSITORY = os.getenv("GITHUB_REPOSITORY", "hintryer/IOSlist")
GITHUB_REPO_URL = os.getenv(
    "GITHUB_REPO_URL",
    f"https://api.github.com/repos/{GITHUB_REPOSITORY}",
)

REQUEST_TIMEOUT = 15


class ReleaseError(RuntimeError):
    """GitHub release 操作失败时抛出的业务异常。"""


def _release_api_url() -> str:
    base = GITHUB_REPO_URL.rstrip("/")
    if "/releases" in base:
        return base
    if "api.github.com/repos/" in base:
        return f"{base}/releases"
    if base.startswith("http"):
        match = re.search(r"github\.com/([^/]+/[^/]+)", base)
        if match:
            return f"https://api.github.com/repos/{match.group(1)}/releases"
    return f"https://api.github.com/repos/{base.strip('/')}/releases"


def get_releases() -> list[dict]:
    """获取仓库的全部 GitHub releases。"""
    headers = {"Accept": "application/vnd.github+json"}
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"

    try:
        response = requests.get(
            _release_api_url(),
            headers=headers,
            timeout=REQUEST_TIMEOUT,
        )
        if hasattr(response, "raise_for_status"):
            response.raise_for_status()
        elif getattr(response, "status_code", 200) != 200:
            raise requests.HTTPError(
                f"HTTP {getattr(response, 'status_code', 'unknown')}"
            )
        payload = response.json()
    except requests.RequestException as exc:
        raise ReleaseError("无法获取 GitHub 版本信息") from exc

    if not isinstance(payload, list):
        raise ReleaseError("GitHub 返回了无效的版本数据")
    return payload


def getReleases() -> list[dict]:
    """兼容旧版本的驼峰式函数名."""
    return get_releases()


def _parse_version(tag: str) -> Optional[Version]:
    normalized = str(tag).strip().strip("vV")
    try:
        return Version(normalized)
    except InvalidVersion:
        return None


def get_last_release(draft: bool = False, prerelease: bool = False) -> Optional[dict]:
    """按语义版本号获取最新 release."""
    candidates = []
    for release in get_releases():
        if release.get("draft") and not draft:
            continue
        if release.get("prerelease") and not prerelease:
            continue

        tag = release.get("tag_name")
        parsed = _parse_version(tag) if tag else None
        if parsed is not None:
            candidates.append((parsed, release))

    if not candidates:
        return None
    candidates.sort(key=lambda item: item[0], reverse=True)
    return candidates[0][1]


def getLastRelease(draft: bool = False, prerelease: bool = False) -> Optional[dict]:
    """兼容旧版本的驼峰式函数名."""
    return get_last_release(draft=draft, prerelease=prerelease)


def get_current_version() -> str:
    """从构建环境读取当前版本；未配置时返回空版本字符串."""
    for name in ("IOSLIST_VERSION", "APP_VERSION", "CURRENT_VERSION"):
        value = os.getenv(name)
        if value:
            return value
    return "0.0.0"


def getCurrentVersion() -> str:
    """兼容旧版本的驼峰式函数名."""
    return get_current_version()


def is_current_version_up_to_date(draft: bool = False, prerelease: bool = False,
                                  current_version: Optional[str] = None) -> bool:
    """判断本地版本是否已不低于远程最新版本."""
    release_info = get_last_release(draft=draft, prerelease=prerelease)
    if release_info is None:
        return True

    local = _parse_version(current_version or get_current_version())
    remote = _parse_version(release_info["tag_name"])
    if local is None or remote is None:
        raise ReleaseError("无法解析本地或远程版本号")
    return remote <= local


def isCurrentVersionUpToDate(draft: bool = False, prerelease: bool = False) -> bool:
    """兼容旧版本的驼峰式函数名."""
    return is_current_version_up_to_date(draft=draft, prerelease=prerelease)


def download_file(url: str, destination: Optional[Union[str, Path]] = None) -> Path:
    """流式下载文件，并返回保存后的本地路径."""
    if destination is None:
        destination = Path(url.rsplit("/", 1)[-1].split("?", 1)[0])
    destination = Path(destination)

    headers = {"Accept": "application/octet-stream"}
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"

    try:
        response = requests.get(
            url,
            headers=headers,
            stream=True,
            timeout=REQUEST_TIMEOUT,
        )
        if hasattr(response, "raise_for_status"):
            response.raise_for_status()
        elif getattr(response, "status_code", 200) != 200:
            raise requests.HTTPError(
                f"HTTP {getattr(response, 'status_code', 'unknown')}"
            )

        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("wb") as output:
            chunks = getattr(response, "iter_content", None)
            if callable(chunks):
                for chunk in chunks(chunk_size=1024 * 1024):
                    if chunk:
                        output.write(chunk)
            else:
                output.write(getattr(response, "content", b""))
    except requests.RequestException as exc:
        raise ReleaseError(f"无法下载文件: {url}") from exc
    except OSError as exc:
        raise ReleaseError(f"无法写入文件: {destination}") from exc

    return destination


def downloadFile(url: str, destination: Optional[Union[str, Path]] = None) -> Path:
    """兼容旧版本的驼峰式函数名."""
    return download_file(url, destination)


def download_last_release_file(file_name: str, prerelease: bool = False,
                              destination: Optional[Union[str, Path]] = None) -> Path:
    """下载最新 release 中指定名称的资源."""
    release_info = get_last_release(prerelease=prerelease)
    if release_info is None:
        raise ReleaseError("没有可用的发布版本")

    for asset in release_info.get("assets", []):
        if asset.get("name") == file_name:
            return download_file(asset["browser_download_url"], destination)

    raise ReleaseError(f"在最新发布中找不到资源: {file_name}")


def downloadLastReleaseFile(fileName: str, prerelease: bool = False) -> Path:
    """兼容旧版本的驼峰式函数名."""
    return download_last_release_file(fileName, prerelease=prerelease)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="查询或下载 GitHub 发布资源")
    parser.add_argument("--repo", help="仓库地址或 GitHub API 地址")
    parser.add_argument("--draft", action="store_true", help="允许包含草稿")
    parser.add_argument("--prerelease", action="store_true", help="允许包含预发布")
    parser.add_argument("--asset", help="要下载的资源文件名")
    parser.add_argument("--output", help="下载后的保存路径")
    parser.add_argument("--json", action="store_true", help="以 JSON 格式输出版本信息")
    return parser


def main(argv: Optional[Iterable[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)

    global GITHUB_REPO_URL
    if args.repo:
        GITHUB_REPO_URL = args.repo

    try:
        release = get_last_release(draft=args.draft, prerelease=args.prerelease)
        if release is None:
            raise ReleaseError("没有可用的发布版本")

        if args.asset:
            path = download_last_release_file(
                args.asset,
                prerelease=args.prerelease,
                destination=args.output,
            )
            print(path)
        elif args.json:
            import json

            print(json.dumps(release, ensure_ascii=False))
        else:
            print(release["tag_name"])
        return 0
    except (ReleaseError, KeyError) as exc:
        print(f"错误: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())