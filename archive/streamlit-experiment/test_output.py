"""Test actual output from rule_engine"""
from utils.rule_engine import generate_fix_and_rules

# Test with the sample input
result = generate_fix_and_rules(
    task_type="正式作品说明材料",
    current_output="本工具通过智能化能力赋能知识工作者，打造高效闭环，实现全面提升。",
    correction_feedback="这个太 AI 了，也太虚了。痛点不痛，不像真实工作场景。请改得更像正式作品说明材料。"
)

print("="*80)
print("REPAIRED DRAFT:")
print("="*80)
print(result['revised_version'])
print("\n" + "="*80)
print("HIDDEN DELIVERY STANDARD:")
print("="*80)
for rationale in result['revision_rationale']:
    print(f"• {rationale}")

print("\n" + "="*80)
print(f"CANDIDATE ECHORULES: {len(result['candidate_rules'])} rules")
print("="*80)
for rule in result['candidate_rules']:
    print(f"\nRule: {rule['rule_name']}")
    print(f"When: {rule['trigger_condition']}")
    print(f"Content: {rule['rule_content']}")

print("\n" + "="*80)
print("NEXT-TIME PROMPT PATCH:")
print("="*80)
print(result['prompt_patch'][:200] + "...")
