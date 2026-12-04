# IOSlist

用于查询 GitHub Releases，并按语义版本下载指定发布资源。

## 安装

```powershell
python -m pip install -r requirements.txt
```

## 配置

可通过环境变量覆盖仓库和认证信息：

- `GITHUB_REPOSITORY`：仓库名，格式为 `owner/repo`
- `GITHUB_REPO_URL`：完整 GitHub 仓库地址或 GitHub API 地址
- `GITHUB_TOKEN`：可选的 GitHub 访问令牌
- `IOSLIST_VERSION`：本地版本号，用于版本更新检查

## 使用

查询最新稳定版本：

```powershell
python get_releases.py
```

包含预发布并以 JSON 输出：

```powershell
python get_releases.py --prerelease --json
```

下载指定资源：

```powershell
python get_releases.py --asset HSDSync.exe --output dist/HSDSync.exe
```

也可作为 Python 模块调用：

```python
from get_releases import get_last_release, download_last_release_file

release = get_last_release()
path = download_last_release_file("HSDSync.exe", destination="dist/HSDSync.exe")
```

## Scoop Bucket

仓库中的 `bucket/` 目录可作为 Scoop bucket 使用：

```powershell
scoop bucket add ioslist https://github.com/hintryer/IOSlist

# Windows 可执行应用
scoop install ioslist/iloader
scoop install ioslist/piliplus
scoop install ioslist/legado

# iOS/iPadOS IPA（下载到本机，不会在 Windows 上运行）
scoop install ioslist/livecontainer
scoop install ioslist/airbeep
scoop install ioslist/asspp
scoop install ioslist/ipadn
scoop install ioslist/wqfiles
scoop install ioslist/tieba-pure-ios
scoop install ioslist/zhihu-minus-minus
scoop install ioslist/douduo
scoop install ioslist/guoduo
scoop install ioslist/legado-multiplatform-test
```

重新生成全部 manifest：

```powershell
python generate_bucket.py
```

说明：

- `iloader`、`piliplus`、`legado` 是可在 Windows 上运行的应用。
- LiveContainer、AirBeep、Asspp、iPadn、WQFiles、Tieba Pure、知乎--、DouDuo、GuoDuo 和 Legado 多平台测试包会下载对应 IPA 资源；需要用 SideStore、AltStore 等工具侧载到 iOS/iPadOS。
- Swipt 提供 npm CLI 包 `@swipt/cli`，可通过 `scoop install ioslist/swipt` 安装；它不是独立 Windows 可执行文件或 iOS IPA。

## SideStore / AltStore Source

将以下地址添加到 SideStore 或 AltStore：

```text
https://raw.githubusercontent.com/hintryer/IOSlist/main/list.json
```

重新生成 source：

```powershell
python build_source.py
```

说明：

- `list.json` 自动收集 `bucket/` 中所有 `.ipa` 下载条目。
- Windows 应用不会加入 iOS source。