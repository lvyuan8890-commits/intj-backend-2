# -*- coding: utf-8 -*-
"""
Agent增强功能测试
验证思维链、策略工具、动态路由等新功能
"""

import asyncio
import sys
sys.path.insert(0, '.')

from app.services.critic_agent import critic_agent, ThinkingChain, SubProblem
from app.services.strategy_agent import strategy_agent, ToolType


async def test_chain_of_thought():
    """测试思维链分析"""
    print("\n" + "="*50)
    print("🧠 测试思维链分析 (chain_of_thought)")
    print("="*50)
    
    test_input = "我最近工作压力好大，感觉总是做不完，完全没有方向"
    
    thinking_chain = await critic_agent.chain_of_thought(test_input)
    
    print(f"\n📝 输入: {test_input}")
    print(f"\n🔗 推理路径: {thinking_chain.reasoning_path}")
    print("\n📊 思维步骤:")
    for step in thinking_chain.steps:
        print(f"  [{step.step_type}] {step.content} (置信度: {step.confidence})")
    
    print(f"\n✅ 结论: {thinking_chain.conclusion}")
    print(f"💡 关键洞察: {thinking_chain.key_insight}")
    
    return True


async def test_problem_decomposition():
    """测试问题拆解"""
    print("\n" + "="*50)
    print("🔍 测试问题拆解 (problem_decomposition)")
    print("="*50)
    
    test_input = "我应该选择这份高薪但压力大的工作，还是留在现在舒适区？这个决定让我很焦虑"
    
    sub_problems = await critic_agent.problem_decomposition(test_input)
    
    print(f"\n📝 输入: {test_input}")
    print("\n📋 子问题拆解:")
    for sp in sub_problems:
        deps = f" (依赖: {sp.dependencies})" if sp.dependencies else ""
        print(f"  {sp.id}. [{sp.priority}] {sp.question}{deps}")
    
    return True


async def test_strategy_tool_selection():
    """测试策略工具选择"""
    print("\n" + "="*50)
    print("🛠️ 测试工具选择 (select_tools)")
    print("="*50)
    
    test_cases = [
        "我不知道应该选择A还是B，很难权衡",
        "为什么我总是拖延，这个问题反复出现",
        "我的职业发展遇到瓶颈了，不知道有什么机会",
        "手上任务太多，不知道先做哪个"
    ]
    
    for test_input in test_cases:
        recommendations = await strategy_agent.select_tools(test_input)
        print(f"\n📝 输入: {test_input}")
        print("📦 推荐工具:")
        for rec in recommendations:
            print(f"  - {rec.tool_type.value}: {rec.reason} (优先级: {rec.priority})")
    
    return True


async def test_tool_output():
    """测试工具输出生成"""
    print("\n" + "="*50)
    print("📊 测试工具输出 (generate_tool_output)")
    print("="*50)
    
    test_input = "我不知道应该选择换工作还是继续深造"
    
    # 测试五问法
    output = await strategy_agent.generate_tool_output(
        ToolType.FIVE_WHYS, 
        "context", 
        test_input
    )
    
    print(f"\n📝 输入: {test_input}")
    print(f"🔧 工具: {output.title}")
    print(f"📄 摘要: {output.summary}")
    print("📌 下一步建议:")
    for step in output.next_steps:
        print(f"  • {step}")
    
    return True


async def test_basic_analysis():
    """测试基础分析功能"""
    print("\n" + "="*50)
    print("📈 测试基础分析 (analyze)")
    print("="*50)
    
    test_input = "我感觉自己永远都做不好任何事情"
    
    analysis = await critic_agent.analyze(test_input)
    
    print(f"\n📝 输入: {test_input}")
    print(f"😊 情绪状态: {analysis.emotional_state}")
    print(f"⚠️ 风险等级: {analysis.risk_level}")
    print(f"🧩 认知扭曲: {[d.name for d in analysis.distortions]}")
    print(f"💭 核心信念: {analysis.core_belief}")
    print(f"🎯 建议策略: {analysis.suggested_strategy}")
    
    return True


async def main():
    """运行所有测试"""
    print("\n" + "🚀"*20)
    print("        Agent 架构增强 - 功能验证测试")
    print("🚀"*20)
    
    tests = [
        ("基础分析", test_basic_analysis),
        ("思维链分析", test_chain_of_thought),
        ("问题拆解", test_problem_decomposition),
        ("工具选择", test_strategy_tool_selection),
        ("工具输出", test_tool_output),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            result = await test_func()
            results.append((name, "✅ 通过" if result else "❌ 失败"))
        except Exception as e:
            results.append((name, f"❌ 错误: {e}"))
    
    print("\n" + "="*50)
    print("📋 测试结果汇总")
    print("="*50)
    for name, result in results:
        print(f"  {name}: {result}")
    
    passed = sum(1 for _, r in results if "✅" in r)
    print(f"\n总计: {passed}/{len(results)} 通过")


if __name__ == "__main__":
    asyncio.run(main())
