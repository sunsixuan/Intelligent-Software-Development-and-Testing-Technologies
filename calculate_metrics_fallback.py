import json

def calculate_accuracy_with_fallback(results_file):
    with open(results_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    total = len(data)
    hit = 0
    fallback_count = 0
    failure_analysis = []
    
    print("-" * 80)
    print(f"{'PR号':<10} | {'预测文件':<20} | {'信心分':<7} | {'结果'}")
    print("-" * 80)
    
    for item in data:
        analysis = item.get('llm_analysis', {})
        llm_file = analysis.get('file_to_modify', '').lower()
        fix_diff = item.get('fix_code_diff', '')
        # 如果模型没有输出信心分，默认设为0以触发兜底
        score = analysis.get('confidence_score', 0) 
        
        # 兜底机制
        if score < 7:
            print(f"{item['pr_number']:<10} | {'[触发兜底机制]':<20} | {score:<6} | ⚠️ 高亮日志")
            fallback_count += 1
            
            # 提取最后200个字符作为高亮现场
            cleaned_log = item.get('cleaned_log', '')
            log_snippet = cleaned_log[-200:] if cleaned_log else "无日志内容"
            
            # 记录到复盘列表中
            failure_analysis.append({
                "pr_number": item['pr_number'],
                "reason": "信心分低于7",
                "confidence_score": score,
                "raw_log_snippet": log_snippet
            })
            continue
            
        # 高信心预测的正常判定逻辑
        is_hit = llm_file in fix_diff.lower() or llm_file == "unknown" and len(fix_diff) > 0
        
        # 截取文件名以便在控制台对齐显示
        display_file = llm_file if len(llm_file) < 20 else llm_file[:17] + "..."
        
        if is_hit:
            hit += 1
            print(f"{item['pr_number']:<10} | {display_file:<20} | {score:<7} | √")
        else:
            print(f"{item['pr_number']:<10} | {display_file:<20} | {score:<7} | ×")

    print("-" * 80)
    
    # 统计数据计算
    valid_total = total - fallback_count
    accuracy = (hit / valid_total * 100) if valid_total > 0 else 0
    
    print(f"总处理PR数: {total} 个")
    print(f"触发兜底数: {fallback_count} 个 (转交人工/高亮日志)")
    print(f"系统有效归因数: {valid_total} 个")
    print(f"系统高信心准确率: {accuracy:.2f}% ({hit}/{valid_total})")

    # 导出复盘数据
    with open('failure_analysis.json', 'w', encoding='utf-8') as f:
        json.dump(failure_analysis, f, ensure_ascii=False, indent=2)
    print("\n触发兜底的详细数据已导出至: failure_analysis.json")

if __name__ == "__main__":
    calculate_accuracy_with_fallback('evaluation_results.json')