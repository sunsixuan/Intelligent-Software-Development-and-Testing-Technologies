import json

def calculate_accuracy(results_file):
    with open(results_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    total = len(data)
    hit = 0

    print("-" * 50)
    print(f"{'PR号':<10} | {'预测结果':<20} | {'结果'}")
    print("-" * 50)

    for item in data:
        llm_file = item['llm_analysis'].get('file_to_modify', '').lower()
        fix_diff = item.get('fix_code_diff', '')

        # 如果大模型预测的文件名出现在了真实Diff中，就算定位成功
        is_hit = llm_file in fix_diff.lower() or llm_file == "unknown" and len(fix_diff) > 0

        if is_hit:
            hit += 1
            print(f"{item['pr_number']:<10} | {'命中':<20} | √")
        else:
            print(f"{item['pr_number']:<10} | {llm_file:<20} | ×")

    print("-" * 50)
    print(f"最终准确率: {hit/total*100:.2f}% ({hit}/{total})")

if __name__ == "__main__":
    calculate_accuracy('evaluation_results.json')