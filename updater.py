#!/usr/bin/env python3
"""
P2F (PoE2 Foundry) 零依赖只读版本检查模块（Python 3.9+ 标准库）
- 查询 GitHub 官方 Releases 版本信息
- 通过 Git 手动审查和更新；禁止下载并执行未经签名验证的更新包
"""
from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent
VERSION_FILE = ROOT / "VERSION"
GITHUB_REPO = "11wonder/poe2-foundry"
LATEST_RELEASE_API = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
LATEST_RELEASE_WEB = f"https://github.com/{GITHUB_REPO}/releases/latest"
UPDATE_DISABLED_MESSAGE = "应用内安装更新已禁用。请通过 Git 审查并更新当前 fork，然后手动重启。"

HEADERS = {
    "User-Agent": "PoE2-Foundry-Updater/1.0",
    "Accept": "application/vnd.github+json",
}


def get_local_version() -> str:
    if VERSION_FILE.exists():
        v = VERSION_FILE.read_text(encoding="utf-8").strip()
        if v:
            return v.lstrip("vV")
    return "0.1.0"


def parse_version(v: str) -> tuple[int, ...]:
    nums = [int(x) for x in re.findall(r"\d+", (v or "").strip())]
    return tuple(nums) if nums else (0,)


def _build_api_headers() -> dict[str, str]:
    # Public release lookup doesn't need access to the user's GitHub credentials.
    return dict(HEADERS)


def _build_update_payload(
    current: str,
    tag: str,
    download_url: str,
    asset_name: str,
    asset_size: int = 0,
    release_name: str = "",
    release_notes: str = "",
    release_url: str = "",
    published_at: str = "",
    source: str = "github_api",
) -> dict:
    clean_tag = (tag or "").strip()
    latest = clean_tag.lstrip("vV") or current
    norm_tag = clean_tag or f"v{latest}"
    return {
        "ok": True,
        "can_apply": False,
        "current_version": current,
        "latest_version": latest,
        "tag_name": norm_tag,
        "has_update": parse_version(latest) > parse_version(current),
        "release_name": release_name or norm_tag,
        "release_notes": (release_notes or "").strip(),
        "release_url": release_url or f"https://github.com/{GITHUB_REPO}/releases/tag/{norm_tag}",
        "download_url": download_url,
        "asset_name": asset_name,
        "asset_size": asset_size,
        "published_at": published_at,
        "source": source,
    }


def _fetch_from_github_api(current: str, timeout: int) -> dict:
    req = urllib.request.Request(LATEST_RELEASE_API, headers=_build_api_headers())
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    tag = (data.get("tag_name") or "").strip()
    latest = tag.lstrip("vV") or current

    # 优先选择挂载的 all-in-one.zip 附件，其次回退 GitHub 自动生成的 zipball
    download_url = ""
    asset_name = ""
    asset_size = 0
    for asset in (data.get("assets") or []):
        aname = (asset.get("name") or "").strip()
        if aname.lower().endswith(".zip"):
            download_url = asset.get("browser_download_url") or ""
            asset_name = aname
            asset_size = int(asset.get("size") or 0)
            break
    if not download_url:
        download_url = data.get("zipball_url") or ""
        asset_name = f"poe2-foundry-{tag or latest}.zip"

    return _build_update_payload(
        current=current,
        tag=tag,
        download_url=download_url,
        asset_name=asset_name,
        asset_size=asset_size,
        release_name=data.get("name") or tag or f"v{latest}",
        release_notes=data.get("body") or "",
        release_url=data.get("html_url") or f"https://github.com/{GITHUB_REPO}/releases",
        published_at=data.get("published_at") or "",
        source="github_api",
    )


def _fetch_from_web_redirect(current: str, timeout: int) -> dict:
    """绕过 api.github.com 限流：通过 github.com/releases/latest 重定向与 expanded_assets 获取最新版本。"""
    web_headers = {"User-Agent": "PoE2-Foundry-Updater/1.0"}
    req = urllib.request.Request(LATEST_RELEASE_WEB, headers=web_headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        final_url = resp.geturl() or ""

    m = re.search(r"/releases/tag/([^/?#]+)", final_url)
    if not m:
        raise RuntimeError(f"无法从重定向地址解析版本标签：{final_url}")
    tag = urllib.parse.unquote(m.group(1)).strip()

    download_url = ""
    asset_name = ""
    # 尝试从 expanded_assets 页面找到官方挂载的 .zip 整合包
    try:
        assets_url = f"https://github.com/{GITHUB_REPO}/releases/expanded_assets/{urllib.parse.quote(tag)}"
        areq = urllib.request.Request(assets_url, headers=web_headers)
        with urllib.request.urlopen(areq, timeout=timeout) as aresp:
            html = aresp.read().decode("utf-8", errors="ignore")
        am = re.search(r'href="(/' + re.escape(GITHUB_REPO) + r'/releases/download/[^"]+\.zip)"', html, re.IGNORECASE)
        if am:
            rel_href = am.group(1)
            download_url = f"https://github.com{rel_href}"
            asset_name = urllib.parse.unquote(rel_href.rsplit("/", 1)[-1])
    except Exception:
        pass

    if not download_url:
        download_url = f"https://github.com/{GITHUB_REPO}/archive/refs/tags/{urllib.parse.quote(tag)}.zip"
        asset_name = f"poe2-foundry-{tag}.zip"

    return _build_update_payload(
        current=current,
        tag=tag,
        download_url=download_url,
        asset_name=asset_name,
        release_name=tag,
        release_url=f"https://github.com/{GITHUB_REPO}/releases/tag/{tag}",
        source="github_web",
    )


def check_for_update(timeout: int = 12) -> dict:
    """Read public release information from GitHub without credentials."""
    current = get_local_version()
    try:
        return _fetch_from_github_api(current, timeout)
    except Exception:
        pass
    try:
        return _fetch_from_web_redirect(current, timeout)
    except Exception:
        return {
            "ok": False,
            "can_apply": False,
            "current_version": current,
            "error": "无法连接 GitHub 检查更新。请通过 Git 查看当前 fork。",
        }


def apply_update(
    download_url: str | None = None,
    preserve_user_files: bool = True,
    on_status: Callable[[str], None] | None = None,
) -> dict:
    """Fail closed for older callers; an unsigned ZIP cannot update executable code."""
    raise PermissionError(UPDATE_DISABLED_MESSAGE)
