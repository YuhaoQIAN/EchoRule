"""验证实际修复输出效果"""
from utils.rule_engine import generate_fix_and_rules

# 测试典型场景
result = generate_fix_and_rules(
    task_type="正式作品说明材料",
    current_output="本工具通过智能化能力赋能知识工作者，打造高效闭环，实现全面提升。",
    correction_feedback="这个太 AI 了，也太虚了。痛点不痛，不像真实工作场景。请改得更像正式作品说明材料。"
)

print("="*80)
print("【1. REPAIRED DRAFT - 修复后版本】")
print("="*80)
print(result['revised_version'])

print("\n" + "="*80)
print("【2. HIDDEN DELIVERY STANDARD - 交付标准】")
print("="*80)
for rationale in result['revision_rationale']:
    print(f"• {rationale}")

print("\n" + "="*80)
print(f"【3. CANDIDATE ECHORULES - 候选规则: {len(result['candidate_rules'])} 条】")
print("="*80)
for rule in result['candidate_rules']:
    print(f"\n规则: {rule['rule_name']}")
    print(f"触发条件: {rule['trigger_condition']}")
    print(f"规则内容: {rule['rule_content']}")
    print(f"不适用场景: {rule['not_applicable_scenario']}")

print("\n" + "="*80)
print("【4. NEXT-TIME PROMPT PATCH - 下次回响】")
print("="*80)
print(result['prompt_patch'])

print("\n" + "="*80)
print("【5. CHECKLIST - 检查清单】")
print("="*80)
for item in result['checklist']:
    print(f"☐ {item}")
