import json

def module_1_classification_review(failure_file='failure_analysis.json'):
    """模块一：分类复盘打印，展示触发兜底的现场"""
    try:
        with open(failure_file, 'r', encoding='utf-8') as f:
            failures = json.load(f)
    except FileNotFoundError:
        print("未找到 failure_analysis.json，请先运行 calculate_metrics.py")
        return

    print("\n" + "="*60)
    print("模块一：分类复盘")
    print("="*60)
    
    if not failures:
        print("没有 PR 触发兜底机制！")
        return
        
    for item in failures:
        print(f"\n[PR #{item['pr_number']}] 信心分: {item['confidence_score']}")
        print(f"兜底原因: {item['reason']}")
        print("---原始日志高亮---")
        # 打印日志高亮，实际工程中这里可能通过飞书/钉钉机器人发送给开发者
        print(item['raw_log_snippet'].strip()) 
        print("-" * 50)
        print("请人工确认该失败属于哪一类：")
        print("   [ ] 环境依赖缺失   [ ] CI配置复杂性   [ ] 模型提取幻觉   [ ] 其他")

def module_2_attribution_comparison(eval_file='evaluation_results.json'):
    """模块二：生成 Markdown 格式的归因对比表"""
    try:
        with open(eval_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except FileNotFoundError:
        print("未找到 evaluation_results.json！")
        return

    print("\n" + "="*80)
    print("模块二：归因对比表 (直接复制至 Markdown/论文)")
    print("="*80)
    
    # 打印Markdown表头
    print("| PR号 | 模型诊断出的根因 (简述) | 真实 Fix 逻辑 (核心 Diff) |")
    print("| :--- | :---------------------- | :------------------------- |")
    
    for item in data:
        # 处理大模型的根因
        model_cause = item.get('llm_analysis', {}).get('root_cause', '未输出')
        model_cause_short = model_cause.replace('\n', ' ')
        if len(model_cause_short) > 25:
            model_cause_short = model_cause_short[:25] + "..."
            
        # 处理真实的Fix代码
        fix_diff = item.get('fix_code_diff', '')
        # 找出真实的+或-的代码行
        core_diff_lines = [
            line for line in fix_diff.split('\n') 
            if (line.startswith('+') or line.startswith('-')) 
            and not line.startswith('+++') 
            and not line.startswith('---')
        ]
        
        if core_diff_lines:
            true_fix = " ".join(core_diff_lines).replace('\n', ' ')
        else:
            true_fix = fix_diff.replace('\n', ' ')
            
        if len(true_fix) > 30:
            true_fix = true_fix[:30] + "..."
        if not true_fix.strip():
            true_fix = "N/A"
            
        # 打印表格行
        print(f"| {item['pr_number']} | {model_cause_short} | {true_fix} |")

if __name__ == "__main__":
    module_1_classification_review()
    module_2_attribution_comparison()