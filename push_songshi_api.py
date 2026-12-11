"""通过 GitHub REST API 上传宋史仓库（绕过 github.com 域名封锁，走 api.github.com）。
使用 Python 标准库 urllib + base64，代理读环境变量 https_proxy。"""
import os
import sys
import ssl
import json
import base64
import subprocess
import urllib.request
import urllib.error

ROOT = sys.argv[1] if len(sys.argv) > 1 else \
    "C:/Users/Administrator/Desktop/LaTex/宋史"
OWNER, REPO = "jixian-guji", "songshi-zhvt"
API = "https://api.github.com/repos/%s/%s" % (OWNER, REPO)
MSG = (
    "《宋史》四百九十六卷竖排全本十一册：4072004字，论曰206赞曰18，"
    "定字PUA51处+扩展区28种，零丢字"
)

# 从 git 凭据取 token
raw = subprocess.check_output(
    ["git", "credential", "fill"],
    input=b"protocol=https\nhost=github.com\n\n",
)
TOKEN = ""
for line in raw.decode(errors="ignore").splitlines():
    if line.startswith("password="):
        TOKEN = line[len("password="):]
assert TOKEN, "no token"

ctx = ssl._create_unverified_context()
opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx))


def ensure_repo():
    """仓库不存在则建仓（走 jixian-guji 组织，需 token 有 admin:org 或 public_repo 权限）。"""
    url = "https://api.github.com/orgs/%s/repos" % OWNER
    payload = {"name": REPO, "description": "《宋史》四百九十六卷竖排全本十一册",
               "private": False, "auto_init": False}
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"), method="POST",
        headers={
            "Authorization": "token " + TOKEN,
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "User-Agent": "zhvt-api-push",
        })
    try:
        with opener.open(req, timeout=60) as r:
            print("仓库已建 %s" % REPO, flush=True)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="ignore")
        if e.code == 422 and "already exists" in body:
            print("仓库已存在 %s" % REPO, flush=True)
        else:
            raise


def call(method, path, payload=None, retries=3):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        API + path, data=data, method=method,
        headers={
            "Authorization": "token " + TOKEN,
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "User-Agent": "zhvt-api-push",
        },
    )
    last = None
    for attempt in range(retries):
        try:
            with opener.open(req, timeout=180) as r:
                body = r.read().decode("utf-8")
                return json.loads(body) if body else {}
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="ignore")
            if e.code == 422 and "already exists" in body:
                return {"_exists": True}
            raise
        except Exception as e:
            last = e
            if attempt < retries - 1:
                print("  重试 %d: %s" % (attempt + 1, e), flush=True)
    raise last


ensure_repo()

# 收集待传文件（跳过 .git 与临时文件）
files = []
for root, dirs, fs in os.walk(ROOT):
    dirs[:] = [d for d in dirs if d != ".git"]
    for f in fs:
        p = os.path.join(root, f)
        rel = os.path.relpath(p, ROOT).replace("\\", "/")
        if rel.startswith("wiki/") or rel.startswith("预览/"):
            continue
        if f.startswith("_repo_create") or f.endswith(".pyc") or f.endswith(".aux") or f.endswith(".log") or f.endswith(".out"):
            continue
        files.append((rel, p))
files.sort()
print("待传文件 %d 个" % len(files), flush=True)

# 空仓库：先用 Contents API 传 README 建立首个 commit（Git Data API 要求非空仓库）
# 仓库已存在时跳过（首 commit 可能已建）
try:
    with open(os.path.join(ROOT, "README.md"), "rb") as fh:
        readme = base64.b64encode(fh.read()).decode("ascii")
    call("PUT", "/contents/README.md",
         {"message": "init: README", "content": readme, "branch": "main"})
    print("  README 已建首个 commit", flush=True)
    base = call("GET", "/git/ref/heads/main")["object"]["sha"]
except Exception as e:
    print("  仓库已有内容，直接用现有 main", flush=True)
    base = call("GET", "/git/ref/heads/main")["object"]["sha"]

# 逐个创建 blob（跳过 README，已在首 commit）
tree = []
for i, (rel, p) in enumerate(files, 1):
    if rel == "README.md":
        continue
    with open(p, "rb") as fh:
        content = base64.b64encode(fh.read()).decode("ascii")
    b = call("POST", "/git/blobs", {"content": content, "encoding": "base64"})
    tree.append({"path": rel, "mode": "100644", "type": "blob", "sha": b["sha"]})
    print("  blob %d/%d %s" % (i, len(files), rel), flush=True)

# 创建 tree（以首 commit 的 tree 为基底，README 保留）
first_tree = call("GET", "/git/commits/" + base)["tree"]["sha"]
t = call("POST", "/git/trees", {"tree": tree, "base_tree": first_tree})
# 创建 commit（parent = 首 commit）
c = call("POST", "/git/commits",
         {"message": MSG, "tree": t["sha"], "parents": [base]})
call("PATCH", "/git/refs/heads/main", {"sha": c["sha"]})
print("完成 commit %s" % c["sha"], flush=True)

# 校验：文件数与远端树一致
ref = call("GET", "/git/ref/heads/main")
rt = call("GET", "/git/trees/" + ref["object"]["sha"] + "?recursive=1")
remote_files = [x["path"] for x in rt["tree"] if x["type"] == "blob"]
print("远端 main %s" % ref["object"]["sha"], flush=True)
print("远端文件 %d / 本地 %d" % (len(remote_files), len(files)), flush=True)
print("一致" if set(remote_files) == set(r for r, _ in files) else "不一致", flush=True)
