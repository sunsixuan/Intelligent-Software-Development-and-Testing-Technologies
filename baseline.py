import json
import re

def advanced_baseline_extract(raw_log):
    """
    高级基线：自动切分 CI 步骤，定位并提取失败步骤的日志。
    """
    if not raw_log: return "No log"
    
    # 使用正则表达式识别GitHub Actions的group结构，即每一个'Run ...'的步骤, 将日志切分成独立的"Step"块
    steps = re.split(r'##\[group\]Run\s+(.*)', raw_log)
    
    # steps是一个列表，奇数位是步骤名称，偶数位是该步骤的日志内容。
    # 遍历所有步骤，寻找包含'exit code 1'的那个步骤
    for i in range(2, len(steps), 2):
        step_name = steps[i-1]
        step_log = steps[i]
        
        if 'exit code 1' in step_log:
            # 找到失败步骤后，提取该步骤的最后50行
            log_lines = step_log.split('\n')
            return f"[{step_name}]\n" + "\n".join(log_lines[-50:])
            
    return "No failed step found via structural analysis."

def run_advanced_baseline():
    with open('raw_logs_dataset.json', 'r', encoding='utf-8') as f:
        dataset = json.load(f)
        
    hit = 0
    total = len(dataset)
    
    print("-" * 50)
    print(f"{'PR号':<9} | {'预测结果':<18} | {'结果'}")
    print("-" * 50)
    
    for item in dataset:
        log = item.get('raw_log')
        diff = item.get('fix_code_diff', '')
        
        extracted = advanced_baseline_extract(log)
        
        # 比对提取到的内容中是否包含了修复的上下文文件
        is_hit = any(line[6:] in extracted for line in diff.split('\n') if line.startswith('+++ b/'))
        
        if is_hit:
            hit += 1
            print(f"{item['pr_number']:<10} | {'命中':<20} | √")
        else:
            print(f"{item['pr_number']:<10} | {'未命中':<19} | ×")
            
    print("-" * 50)
    print(f"基线准确率: {hit/total*100:.2f}%")

if __name__ == "__main__":
    run_advanced_baseline()