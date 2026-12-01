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