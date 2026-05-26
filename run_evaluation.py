import json
from openai import OpenAI

client = OpenAI(
    api_key="", 
    base_url="https://sg.uiuiapi.com/v1"
)

def analyze_log_with_llm(log_content):
    """调用大模型进行根因分析"""
    prompt = f"""
    你是一个资深的 DevOps 工程师。请分析以下截断的 CI 日志，并以严格的 JSON 格式输出分析结果。
    
    日志内容：
    {log_content}
    
    输出必须仅包含 JSON 字符串，格式如下：
    {{
      "failed_step": "简述失败的步骤",
      "root_cause": "简述根本原因",
      "file_to_modify": "需要修改的文件路径 (若无则填unknown)",
      "fix_suggestion": "简要的修复建议",
      "confidence_score": 0-10
    }}
    """
    
    try:
        response = client.chat.completions.create(
            model="gemini-2.5-flash",
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=0  # 确保分析结果稳定
        )
        return json.loads(response.choices[0].message.content)
    except Exception as e:
        return {"error": str(e)}

# 批量处理逻辑
def run_evaluation():
    # 读取清洗后的数据集
    with open('cleaned_logs_dataset.json', 'r', encoding='utf-8') as f:
        dataset = json.load(f)
    
    results = []
    
    for item in dataset:
        print(f"正在分析 PR #{item['pr_number']} ...")
        
        if item.get("cleaned_log"):
            analysis = analyze_log_with_llm(item["cleaned_log"])
            # 将模型分析结果合并到原数据中
            item["llm_analysis"] = analysis
        else:
            item["llm_analysis"] = {"error": "No cleaned log"}
            
        results.append(item)
    
    with open('evaluation_results.json', 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print("\n所有 PR 分析完成，结果已存入 evaluation_results.json")

if __name__ == "__main__":
    run_evaluation()