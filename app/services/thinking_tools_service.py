# -*- coding: utf-8 -*-
"""
Thinking Tools Service - 思维辅助工具服务
提供问题拆解、问答引导、行动规划等功能
"""

import json
import logging
from typing import Dict, List, Optional
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


# ========== 数据模型 ==========

class ThinkingNode(BaseModel):
    """思维节点"""
    id: str
    title: str
    icon: str = ""
    items: List[str] = Field(default_factory=list)
    children: List["ThinkingNode"] = Field(default_factory=list)


class ThinkingTree(BaseModel):
    """问题拆解树"""
    root: str
    root_icon: str = "🎯"
    branches: List[ThinkingNode] = Field(default_factory=list)


class ActionItem(BaseModel):
    """行动项"""
    id: str
    title: str
    is_obstacle: bool = False  # True=障碍, False=行动
    priority: int = 0  # 1-4: 紧急重要/重要/紧急/其他
    status: str = "pending"  # pending/in_progress/done/dropped
    scheduled_date: Optional[str] = None
    feedback: Optional[str] = None


class ActionPlan(BaseModel):
    """行动计划"""
    goal: str
    obstacles: List[ActionItem] = Field(default_factory=list)
    actions: List[ActionItem] = Field(default_factory=list)


# ========== 思维工具服务 ==========

class ThinkingToolsService:
    """思维辅助工具服务"""
    
    def __init__(self):
        self.user_trees: Dict[str, ThinkingTree] = {}
        self.user_plans: Dict[str, ActionPlan] = {}
    
    async def decompose_problem(self, user_id: str, problem: str) -> ThinkingTree:
        """
        问题拆解 - 将大问题分解为子问题
        使用 LLM 生成结构化的思维树
        """
        from app.core.llm import llm_client
        
        prompt = [
            {"role": "system", "content": """你是一位 INTJ 战略思维教练。
用户提出了一个复杂问题，你需要帮助他们拆解成可分析的子问题。

**任务**：将问题拆解为 3 个主要分支，每个分支包含 2-3 个具体子问题或洞察。

**输出格式**（严格 JSON）：
{
  "root": "用户的核心问题（简化表述）",
  "branches": [
    {
      "id": "branch_1",
      "title": "分支标题",
      "icon": "💭",
      "items": ["子问题1", "子问题2", "子问题3"]
    }
  ]
}

**分支设计原则**：
1. 第一个分支：关于"我需要什么"（需求层面）
2. 第二个分支：关于"我是谁"（自我认知）
3. 第三个分支：关于"结论/画像"（输出）

只输出 JSON，不要其他文字。"""},
            {"role": "user", "content": f"我的问题是：{problem}"}
        ]
        
        try:
            response = await llm_client.generate_text(prompt)
            # 清理 JSON
            response = response.strip()
            if response.startswith("```"):
                response = response.split("```")[1]
                if response.startswith("json"):
                    response = response[4:]
            response = response.strip()
            
            data = json.loads(response)
            tree = ThinkingTree(
                root=data.get("root", problem),
                branches=[ThinkingNode(**b) for b in data.get("branches", [])]
            )
            
            # 缓存
            self.user_trees[user_id] = tree
            return tree
            
        except Exception as e:
            logger.error(f"Problem decomposition failed: {e}")
            # 返回默认结构
            return ThinkingTree(
                root=problem,
                branches=[
                    ThinkingNode(id="branch_1", title="需求分析", icon="💭", items=["待分析..."]),
                    ThinkingNode(id="branch_2", title="自我认知", icon="🔍", items=["待分析..."]),
                    ThinkingNode(id="branch_3", title="结论输出", icon="🎭", items=["待分析..."])
                ]
            )
    
    async def get_guide_question(self, user_id: str, branch_id: str, context: str) -> Dict:
        """
        获取引导问题 - 根据当前分支引导用户深入思考
        """
        from app.core.llm import llm_client
        
        tree = self.user_trees.get(user_id)
        branch_title = ""
        if tree:
            for b in tree.branches:
                if b.id == branch_id:
                    branch_title = b.title
                    break
        
        prompt = [
            {"role": "system", "content": f"""你是 INTJ 思维教练。
用户正在探索"{branch_title}"这个维度。
根据他们之前的回答，提出一个深入的引导问题。

**问题设计原则**：
1. 不要问是非题，问开放性问题
2. 引导用户思考自己的假设
3. 挑战用户的表面认知

只输出一个问题，不要其他文字。"""},
            {"role": "user", "content": f"我之前说：{context}"}
        ]
        
        try:
            question = await llm_client.generate_text(prompt)
            return {
                "branch_id": branch_id,
                "question": question.strip(),
                "question_type": "open"
            }
        except Exception as e:
            logger.error(f"Guide question generation failed: {e}")
            return {
                "branch_id": branch_id,
                "question": "你为什么会这么想？背后的假设是什么？",
                "question_type": "default"
            }
    
    async def generate_action_plan(self, user_id: str, goal: str) -> ActionPlan:
        """
        生成行动计划 - 包括障碍识别和行动建议
        """
        from app.core.llm import llm_client
        
        prompt = [
            {"role": "system", "content": """你是 INTJ 执行教练。
用户确定了一个目标，你需要帮助识别障碍并制定行动计划。

**任务**：
1. 识别 2-3 个主要障碍
2. 提出 3-4 个具体行动

**输出格式**（严格 JSON）：
{
  "obstacles": [
    {"id": "obs_1", "title": "障碍描述", "priority": 1}
  ],
  "actions": [
    {"id": "act_1", "title": "行动描述", "priority": 1}
  ]
}

priority: 1=紧急重要, 2=重要不紧急, 3=紧急不重要, 4=不重要
只输出 JSON。"""},
            {"role": "user", "content": f"我的目标是：{goal}"}
        ]
        
        try:
            response = await llm_client.generate_text(prompt)
            response = response.strip()
            if response.startswith("```"):
                response = response.split("```")[1]
                if response.startswith("json"):
                    response = response[4:]
            response = response.strip()
            
            data = json.loads(response)
            plan = ActionPlan(
                goal=goal,
                obstacles=[ActionItem(is_obstacle=True, **o) for o in data.get("obstacles", [])],
                actions=[ActionItem(is_obstacle=False, **a) for a in data.get("actions", [])]
            )
            
            self.user_plans[user_id] = plan
            return plan
            
        except Exception as e:
            logger.error(f"Action plan generation failed: {e}")
            return ActionPlan(
                goal=goal,
                obstacles=[ActionItem(id="obs_1", title="待识别障碍", is_obstacle=True, priority=1)],
                actions=[ActionItem(id="act_1", title="待规划行动", is_obstacle=False, priority=1)]
            )
    
    def update_priority(self, user_id: str, item_id: str, new_priority: int) -> bool:
        """更新优先级"""
        plan = self.user_plans.get(user_id)
        if not plan:
            return False
        
        for item in plan.obstacles + plan.actions:
            if item.id == item_id:
                item.priority = new_priority
                return True
        return False
    
    def update_status(self, user_id: str, item_id: str, new_status: str) -> bool:
        """更新状态"""
        plan = self.user_plans.get(user_id)
        if not plan:
            return False
        
        for item in plan.obstacles + plan.actions:
            if item.id == item_id:
                item.status = new_status
                return True
        return False
    
    def add_feedback(self, user_id: str, item_id: str, feedback: str) -> bool:
        """添加执行反馈"""
        plan = self.user_plans.get(user_id)
        if not plan:
            return False
        
        for item in plan.obstacles + plan.actions:
            if item.id == item_id:
                item.feedback = feedback
                return True
        return False
    
    def get_user_tree(self, user_id: str) -> Optional[ThinkingTree]:
        """获取用户的思维树"""
        return self.user_trees.get(user_id)
    
    def get_user_plan(self, user_id: str) -> Optional[ActionPlan]:
        """获取用户的行动计划"""
        return self.user_plans.get(user_id)


# 全局服务实例
thinking_tools_service = ThinkingToolsService()
