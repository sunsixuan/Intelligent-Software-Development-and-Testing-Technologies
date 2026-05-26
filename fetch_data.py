import requests
import json
import time
import os

os.environ['NO_PROXY'] = '*'

GITHUB_TOKEN = ""
HEADERS = {
    "Authorization": f"token {GITHUB_TOKEN}",
    "Accept": "application/vnd.github.v3+json"
}

REPO = "pandas-dev/pandas"
API_URL = f"https://api.github.com/repos/{REPO}/pulls"
OUTPUT_FILE = "ci_dataset.json"

def load_existing_pr_set():
    """从已有输出文件中读取已保存的 PR 编号集合"""
    if not os.path.exists(OUTPUT_FILE):
        return set()
    try:
        with open(OUTPUT_FILE, 'r', encoding='utf-8') as f:
            existing_data = json.load(f)
        return {item['pr_number'] for item in existing_data}
    except (json.JSONDecodeError, KeyError):
        return set()

def append_new_prs(new_items):
    """将新 PR 列表追加到 JSON 文件中（不覆盖已有内容）"""
    if os.path.exists(OUTPUT_FILE):
        with open(OUTPUT_FILE, 'r', encoding='utf-8') as f:
            existing_data = json.load(f)
    else:
        existing_data = []
    existing_data.extend(new_items)
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(existing_data, f, indent=4, ensure_ascii=False)

def get_pr_diff(pr_number):
    """获取 PR 的具体代码修改内容 (Diff)"""
    diff_url = f"{API_URL}/{pr_number}"
    headers_diff = HEADERS.copy()
    headers_diff["Accept"] = "application/vnd.github.v3.diff"
    res = requests.get(diff_url, headers=headers_diff)
    return res.text if res.status_code == 200 else "获取代码 diff 失败"

def fetch_failed_ci_prs():
    print(f"开始增量拉取 {REPO} 的已合并 PR 列表...")

    # 加载已保存的PR编号集合
    saved_pr_numbers = load_existing_pr_set()
    print(f"检测到已有 {len(saved_pr_numbers)} 个 PR，将跳过重复项。")

    new_buffer = []
    total_collected = len(saved_pr_numbers)
    target_count = 300
    save_interval = 10

    for page in range(5, 200):
        if total_collected >= target_count:
            break

        print(f"\n正在翻阅第 {page} 页...")
        response = requests.get(
            f"{API_URL}?state=closed&sort=updated&direction=desc&per_page=50&page={page}",
            headers=HEADERS
        )
        if response.status_code != 200:
            print(f"API 请求失败: {response.status_code}")
            break

        prs = response.json()
        if not prs:
            break

        for pr in prs:
            if total_collected >= target_count:
                break

            if pr.get("merged_at"):
                pr_number = pr["number"]

                # 如果该PR已经保存过，直接跳过
                if pr_number in saved_pr_numbers:
                    print(f"跳过已保存 PR #{pr_number}")
                    continue

                print(f"检查 PR #{pr_number}: {pr['title'][:20]}...")

                commits_url = pr["commits_url"]
                commits_resp = requests.get(commits_url, headers=HEADERS).json()
                if not isinstance(commits_resp, list):
                    continue

                has_red_cross = False
                for commit in commits_resp:
                    commit_sha = commit["sha"]
                    checks_url = f"https://api.github.com/repos/{REPO}/commits/{commit_sha}/check-runs"
                    checks_resp = requests.get(checks_url, headers=HEADERS)

                    if checks_resp.status_code == 200:
                        check_runs = checks_resp.json().get("check_runs", [])
                        for run in check_runs:
                            if run.get("conclusion") in ["failure", "timed_out"]:
                                has_red_cross = True
                                break
                    if has_red_cross:
                        break

                if has_red_cross:
                    print(f"***命中目标！发现红叉历史，正在提取修复代码...")
                    new_item = {
                        "pr_number": pr_number,
                        "pr_url": pr["html_url"],
                        "title": pr["title"],
                        "status": "Confirmed CI Failure -> Fixed",
                        "fix_code_diff": get_pr_diff(pr_number)
                    }
                    new_buffer.append(new_item)
                    saved_pr_numbers.add(pr_number)
                    total_collected += 1

                    if len(new_buffer) >= save_interval:
                        append_new_prs(new_buffer)
                        print(f"已追加 {len(new_buffer)} 个新 PR。当前总进度: {total_collected}/{target_count}")
                        new_buffer.clear()

                time.sleep(0.5)

    if new_buffer:
        append_new_prs(new_buffer)
        print(f"最终追加 {len(new_buffer)} 个新 PR。")

    print(f"\n成功收集 {total_collected} 个带有【确切红叉】且【附带修复代码】的数据！已保存至 {OUTPUT_FILE}")

if __name__ == "__main__":
    fetch_failed_ci_prs()