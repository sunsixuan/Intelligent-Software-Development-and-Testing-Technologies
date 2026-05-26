import json
import re

def clean_ci_log(raw_log, max_lines=150):
    """
    核心清洗算法：基于锚点回溯法提取高浓度报错上下文
    """
    if not raw_log:
        return "", "No Log"

    lines = raw_log.split('\n')
    
    # 定义高价值的报错特征词（锚点）
    error_keywords = [
        'Traceback (most recent call last):', # Python 致命错误
        'FAILED',                             # 测试失败通用标记
        'npm ERR!',                           # Node.js 错误
        'Error processing',                   # 针对当前翻译问题的特征
        'hook id:',                           # pre-commit 失败特征
        'AssertionError',
        'SyntaxError'
    ]
    
    anchor_index = -1
    
    # 逆序遍历寻找最靠近底部的真实报错锚点
    for i in range(len(lines) - 1, -1, -1):
        line_lower = lines[i].lower()
        if any(keyword.lower() in line_lower for keyword in error_keywords):
            anchor_index = i
            break
            
    # 截取上下文切片(Context Window)
    if anchor_index != -1:
        # 非对称截取：向上多取一点（看执行了什么），向下少取一点（看报错详情）
        start = max(0, anchor_index - int(max_lines * 0.7))
        end = min(len(lines), anchor_index + int(max_lines * 0.3))
        extracted_lines = lines[start:end]
        extraction_method = "Keyword Anchor"
    else:
        # 兜底机制，如果没有匹配到关键字，寻找 GitHub 默认的 exit code 提示
        fallback_end = len(lines)
        for i in range(len(lines) - 1, -1, -1):
            if 'Process completed with exit code 1.' in lines[i]:
                fallback_end = i + 5 # 包含这句话并往下宽裕几行
                break
        
        start = max(0, fallback_end - max_lines)
        extracted_lines = lines[start:fallback_end]
        extraction_method = "Fallback Tail (兜底尾部截取)"

    # 正则去除时间戳
    timestamp_pattern = re.compile(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d+Z\s?')
    extracted_lines = [timestamp_pattern.sub('', line) for line in extracted_lines]

    cleaned_text = "\n".join(extracted_lines)
    return cleaned_text, extraction_method


def main():
    # 读取上一阶段生成的原始数据集
    input_file = 'raw_logs_dataset.json'
    output_file = 'cleaned_logs_dataset.json'

    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            dataset = json.load(f)
    except FileNotFoundError:
        print(f"找不到输入文件 {input_file}，请确认上一步抓取脚本是否成功执行。")
        return

    print(f"开始清洗 {len(dataset)} 个 PR 的日志数据...\n")

    cleaned_dataset = []
    dropped_count = 0 # 记录被剔除的无效样本数量

    for pr_data in dataset:
        pr_number = pr_data.get('pr_number', 'Unknown')
        raw_log = pr_data.get('raw_log')

        if raw_log:
            original_len = len(raw_log)
            # 执行清洗，最大保留150行上下文
            cleaned_text, method = clean_ci_log(raw_log, max_lines=150)
            cleaned_len = len(cleaned_text)
            compression_ratio = (cleaned_len / original_len) * 100 if original_len > 0 else 0

            # 只有在存在原始日志的情况下，才组装干净的数据字典
            clean_data = {
                "pr_number": pr_number,
                "pr_url": pr_data.get("pr_url"),
                "title": pr_data.get("title"),
                "status": pr_data.get("status"),
                "fix_code_diff": pr_data.get("fix_code_diff"),
                "cleaned_log": cleaned_text,
                "extraction_method": method
            }
            
            print(f"PR #{pr_number}: {method}")
            print(f"长度压缩: {original_len} -> {cleaned_len} 字符 ({compression_ratio:.2f}%)")
            
            # 将有效样本加入最终列表
            cleaned_dataset.append(clean_data)
        else:
            # 遇到无日志的样本，仅打印提示，不执行append操作，从而从最终文件中剔除
            print(f"⚠️ PR #{pr_number}: 无原始日志可清洗，已从数据集中剔除。")
            dropped_count += 1

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(cleaned_dataset, f, ensure_ascii=False, indent=2)

    print("\n" + "="*40)
    print(f"清洗完成！数据已保存至 {output_file}")
    print(f"原始样本数: {len(dataset)}")
    print(f"剔除无日志样本数: {dropped_count}")
    print(f"最终保留有效样本数: {len(cleaned_dataset)}")
    print("="*40)

if __name__ == "__main__":
    main()