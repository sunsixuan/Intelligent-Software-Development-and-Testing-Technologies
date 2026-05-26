import json
import requests
import time
import os

os.environ['NO_PROXY'] = '*' 

GITHUB_TOKEN = ""
HEADERS = {
    "Authorization": f"Bearer {GITHUB_TOKEN}",
    "Accept": "application/vnd.github.v3+json"
}

def extract_repo_info(pr_url):
    parts = pr_url.split('/')
    return parts[3], parts[4], parts[6]

def get_failed_ci_logs(pr_url):
    owner, repo, pr_number = extract_repo_info(pr_url)
    
    # 获取该PR的所有Commits
    commits_url = f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}/commits"
    commits_res = requests.get(commits_url, headers=HEADERS)
    if commits_res.status_code != 200:
        return None
    commits = commits_res.json()
    
    # 倒序遍历，寻找触发CI爆红的那个Commit
    for commit in reversed(commits):
        sha = commit['sha']
        checks_url = f"https://api.github.com/repos/{owner}/{repo}/commits/{sha}/check-runs"
        checks_res = requests.get(checks_url, headers=HEADERS)
        check_runs = checks_res.json().get('check_runs', [])
        
        for run in check_runs:
            if run.get('conclusion') == 'failure':
                job_name = run.get('name', '').lower()
        
                # 过滤掉无用的聚合器Job
                if 'alls-green' in job_name or 'status check' in job_name:
                    print(f"跳过无用的聚合器 Job: {job_name}")
                    continue

                job_id = run['id']
                print(f"找到失败的 Job ID: {job_id} (Commit: {sha[:7]})")
                
                # 下载日志
                logs_url = f"https://api.github.com/repos/{owner}/{repo}/actions/jobs/{job_id}/logs"
                # API 默认返回302重定向到真实的文本地址，allow_redirects=True会自动处理
                logs_res = requests.get(logs_url, headers=HEADERS, allow_redirects=True)
                
                if logs_res.status_code == 200:
                    return logs_res.text
                elif logs_res.status_code == 410:
                    print("日志已被 GitHub 清理（超过 90 天）")
                    return None
                    
    return None

def main():
    # 读取原始数据集
    try:
        with open('ci_dataset.json', 'r', encoding='utf-8') as f:
            dataset = json.load(f)
            # 读取已有输出文件，避免重复处理
        existing_output = []
        processed_pr_numbers = set()
        if os.path.exists('raw_logs_dataset.json'):
            with open('raw_logs_dataset.json', 'r', encoding='utf-8') as f:
                existing_output = json.load(f)
            processed_pr_numbers = {item['pr_number'] for item in existing_output}
            print(f"检测到已有 {len(processed_pr_numbers)} 个 PR 已处理，将跳过。")
    except FileNotFoundError:
        print("找不到 ci_dataset.json 文件！")
        return

    print(f"共发现 {len(dataset)} 个 PR 需要处理。开始批量抓取...\n")

    if os.path.exists('raw_logs_dataset.json'):
        with open('raw_logs_dataset.json', 'r', encoding='utf-8') as f:
            output_data = json.load(f)
    else:
        output_data = []
    processed_pr_numbers = {item['pr_number'] for item in output_data}
    print(f"已有 {len(processed_pr_numbers)} 个 PR 已处理，将跳过重复项。")

    success_count = 0
    fail_count = 0

    # 遍历抓取
    for index, pr_data in enumerate(dataset):
        pr_number = pr_data.get('pr_number', 'Unknown')
        if pr_number in processed_pr_numbers:
            print(f"[{index + 1}/{len(dataset)}] 跳过已处理 PR #{pr_number}")
            continue

        pr_url = pr_data.get('pr_url', '')
        
        print(f"[{index + 1}/{len(dataset)}] 正在处理 PR #{pr_number} ...")
        
        raw_log = get_failed_ci_logs(pr_url)
        
        # 将原有数据复制，并新增raw_log字段
        enriched_data = pr_data.copy() 
        
        if raw_log:
            enriched_data['raw_log'] = raw_log
            print(f"成功获取日志，长度: {len(raw_log)} 字符")
            success_count += 1
        else:
            enriched_data['raw_log'] = None
            print(f"未能获取有效日志")
            fail_count += 1
            
        output_data.append(enriched_data)
        
        # 实时将当前进度安全地写入JSON文件
        with open('raw_logs_dataset.json', 'w', encoding='utf-8') as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2)
            
        time.sleep(1.5) # 防止触发API限制

    print("-" * 30)
    print(f"批量执行完毕！")
    print(f"成功: {success_count}, 失败: {fail_count}")
    print("所有数据（含原始日志）已安全存入 [ raw_logs_dataset.json ]")

if __name__ == "__main__":
    main()