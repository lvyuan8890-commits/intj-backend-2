# -*- coding: utf-8 -*-
"""
测试工具Agent - 验证能生成真正有价值的内容
"""

import asyncio
import sys
sys.path.insert(0, '.')

from app.services.tool_agents import tool_dispatcher


async def test_decision_matrix():
    """测试决策矩阵"""
    print("\n" + "="*60)
    print("📊 测试决策矩阵Agent")
    print("="*60)
    
    user_input = "我应该接受这份高薪但需要996的工作，还是留在现在相对轻松但薪资一般的公司？"
    
    result = await tool_dispatcher.dispatch(user_input, "decision")
    
    print(f"\n🔧 工具: {result['tool_name']}")
    data = result['data']
    
    print(f"\n📌 问题: {data.get('question', 'N/A')}")
    print("\n📋 选项分析:")
    for opt in data.get('options', []):
        print(f"\n  【{opt.get('name')}】评分: {opt.get('score')}/10")
        print(f"    优点: {', '.join(opt.get('pros', []))}")
        print(f"    缺点: {', '.join(opt.get('cons', []))}")
    
    print(f"\n✅ 推荐: {data.get('recommendation', 'N/A')}")
    print(f"💡 洞察: {data.get('key_insight', 'N/A')}")


async def test_five_whys():
    """测试五问法"""
    print("\n" + "="*60)
    print("🔍 测试五问法Agent")
    print("="*60)
    
    user_input = "我总是拖延，明知道事情很重要但就是不想开始做"
    
    result = await tool_dispatcher.dispatch(user_input, "five_whys")
    
    print(f"\n🔧 工具: {result['tool_name']}")
    data = result['data']
    
    print(f"\n📌 表面问题: {data.get('surface_problem', 'N/A')}")
    print("\n🔗 追问链:")
    for item in data.get('why_chain', []):
        level = item.get('level', '?')
        q = item.get('question', 'N/A')
        a = item.get('answer', 'N/A')
        print(f"  第{level}层: {q}")
        print(f"         → {a}")
    
    print(f"\n🎯 根本原因: {data.get('root_cause', 'N/A')}")
    print(f"💪 行动建议: {data.get('action_suggestion', 'N/A')}")


async def test_swot():
    """测试SWOT分析"""
    print("\n" + "="*60)
    print("📈 测试SWOT分析Agent")
    print("="*60)
    
    user_input = "我在考虑从大厂程序员转型做自媒体，不知道这条路是否可行"
    
    result = await tool_dispatcher.dispatch(user_input, "swot")
    
    print(f"\n🔧 工具: {result['tool_name']}")
    data = result['data']
    
    print(f"\n📌 背景: {data.get('context', 'N/A')}")
    
    print("\n💪 优势 (Strengths):")
    for s in data.get('strengths', []):
        print(f"  • {s}")
    
    print("\n⚠️ 劣势 (Weaknesses):")
    for w in data.get('weaknesses', []):
        print(f"  • {w}")
    
    print("\n🌟 机会 (Opportunities):")
    for o in data.get('opportunities', []):
        print(f"  • {o}")
    
    print("\n🔥 威胁 (Threats):")
    for t in data.get('threats', []):
        print(f"  • {t}")
    
    print(f"\n🎯 战略建议: {data.get('strategy', 'N/A')}")


async def test_priority():
    """测试优先级矩阵"""
    print("\n" + "="*60)
    print("⏰ 测试优先级矩阵Agent")
    print("="*60)
    
    user_input = "我每天都很忙，要回复微信消息、开会、写代码、学习新技术、刷社交媒体，感觉时间不够用"
    
    result = await tool_dispatcher.dispatch(user_input, "priority")
    
    print(f"\n🔧 工具: {result['tool_name']}")
    data = result['data']
    
    print("\n📋 任务分析:")
    for task in data.get('tasks', []):
        action = task.get('action', 'N/A')
        emoji = {"立即做": "🔴", "计划做": "🟡", "委托": "🔵", "删除": "⚪"}.get(action, "⚫")
        print(f"  {emoji} {task.get('name')}")
        print(f"     紧急:{task.get('urgent')} 重要:{task.get('important')} → {action}")
        print(f"     理由: {task.get('reason', 'N/A')}")
    
    print(f"\n🔥 现在聚焦: {data.get('focus_now', 'N/A')}")
    print(f"🛑 停止做: {data.get('stop_doing', 'N/A')}")


async def test_auto_detect():
    """测试自动工具检测"""
    print("\n" + "="*60)
    print("🤖 测试自动工具检测")
    print("="*60)
    
    test_cases = [
        "我应该选择考研还是直接工作？",
        "为什么我总是存不下钱？",
        "我想创业，分析一下我的形势",
        "事情太多，不知道先做什么"
    ]
    
    for case in test_cases:
        detected = tool_dispatcher.detect_tool(case)
        print(f"\n📝 输入: {case}")
        print(f"   检测到: {detected}")


async def main():
    print("\n" + "🚀"*20)
    print("       工具Agent测试 - 验证真正有价值的输出")
    print("🚀"*20)
    
    await test_auto_detect()
    await test_decision_matrix()
    await test_five_whys()
    await test_swot()
    await test_priority()
    
    print("\n" + "="*60)
    print("✅ 所有测试完成")
    print("="*60)


if __name__ == "__main__":
    asyncio.run(main())
